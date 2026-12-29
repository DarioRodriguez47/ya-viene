"""One partition of a channel as seen by a consumer group."""

from collections.abc import Sequence
from typing import NamedTuple

from redis.asyncio import Redis
from redis.exceptions import ResponseError

from yaviene_platform.leases import lease_key
from yaviene_platform.partitions import dead_stream_name, stream_name
from yaviene_platform.publisher import EVENT_FIELD, STREAM_MAXLEN

# Reading only while holding the lease, in one step, keeps a worker that was paused past its
# lease from taking entries behind the back of the new owner. Entries a previous owner left
# unacknowledged come first.
_READ = """
local function entries(from)
  local reply = redis.call(
    'XREADGROUP', 'GROUP', ARGV[2], ARGV[3], 'COUNT', ARGV[4], 'STREAMS', KEYS[2], from)
  return reply and reply[1][2] or {}
end
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return {} end
local pending = entries('0')
if #pending > 0 then return pending end
return entries('>')
"""


class Entry(NamedTuple):
    id: str
    fields: dict[str, bytes | str]
    """Empty when the entry was trimmed while still pending."""

    @property
    def event(self) -> bytes | str | None:
        return self.fields.get(EVENT_FIELD)


class PartitionStream:
    def __init__(
        self, redis: Redis, group: str, channel: str, partition: int, *, owner: str, batch_size: int
    ) -> None:
        self._redis = redis
        self._group = group
        self._partition = partition
        self._stream = stream_name(channel, partition)
        self._dead_stream = dead_stream_name(channel)
        self._keys = [lease_key(group, partition), self._stream]
        # The consumer is named after the partition so the next owner inherits what is pending.
        self._args: list[str | int] = [owner, group, str(partition), batch_size]
        self._read = redis.register_script(_READ)

    async def ensure_group(self) -> None:
        try:
            await self._redis.xgroup_create(self._stream, self._group, id="0", mkstream=True)
        except ResponseError as error:
            if not str(error).startswith("BUSYGROUP"):
                raise

    async def read(self) -> list[Entry]:
        reply = await self._read(keys=self._keys, args=self._args)
        return [_entry(entry_id, fields) for entry_id, fields in reply]

    async def acknowledge(self, entry_ids: Sequence[str]) -> None:
        if entry_ids:
            await self._redis.xack(self._stream, self._group, *entry_ids)

    async def dead_letter(self, entry: Entry, reason: str) -> None:
        async with self._redis.pipeline(transaction=True) as pipeline:
            pipeline.xadd(
                self._dead_stream,
                {
                    EVENT_FIELD: entry.event or "",
                    "reason": reason,
                    "partition": self._partition,
                    "entryId": entry.id,
                },
                maxlen=STREAM_MAXLEN,
                approximate=True,
            )
            pipeline.xack(self._stream, self._group, entry.id)
            await pipeline.execute()


def _text(value: bytes | str) -> str:
    return value.decode() if isinstance(value, bytes) else value


def _entry(entry_id: bytes | str, fields: list[bytes | str] | None) -> Entry:
    pairs = fields or []
    names = (_text(name) for name in pairs[::2])
    return Entry(_text(entry_id), dict(zip(names, pairs[1::2], strict=True)))
