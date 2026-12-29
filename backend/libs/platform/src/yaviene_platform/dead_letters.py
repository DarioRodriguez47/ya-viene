"""Operator tool: list the dead-letter events of a channel and send them back to it."""

import argparse
import asyncio
import json
import os
import sys
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Protocol, cast

from pydantic import ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError

from yaviene_platform.contracts import Channel, event_from_json
from yaviene_platform.partitions import dead_stream_name, partition_of, stream_name
from yaviene_platform.publisher import EVENT_FIELD, STREAM_MAXLEN

PAGE_SIZE = 100
EXIT_OK = 0
EXIT_KEPT = 1
EXIT_UNAVAILABLE = 3

# What XRANGE returns to a client that does not decode responses.
type RawEntries = list[tuple[bytes, dict[bytes, bytes]]]

_EXIT_CODES = """\
The broker is read from the REDIS_URL environment variable.

exit codes:
  0  done
  1  replay kept entries that still break the contract
  2  wrong arguments or REDIS_URL not set
  3  Redis failed; entries not yet replayed stay in the dead-letter stream
"""


@dataclass(frozen=True)
class DeadLetter:
    id: str
    partition: str
    reason: str
    event: bytes

    def to_json(self) -> str:
        return json.dumps(
            {
                "id": self.id,
                "partition": self.partition,
                "reason": self.reason,
                "event": self.event.decode(errors="replace"),
            }
        )


class DeadLetters(Protocol):
    def entries(self) -> AsyncIterator[DeadLetter]:
        """Yield, oldest first, the entries present when the iteration starts."""

    async def move(self, letter: DeadLetter, stream: str) -> None:
        """Append the event to the stream and delete the dead letter, both or neither."""


class RedisDeadLetters:
    """The dead-letter stream of a channel. Needs a client that does not decode responses."""

    def __init__(self, redis: Redis, channel: Channel, *, page_size: int = PAGE_SIZE) -> None:
        self._redis = redis
        self._stream = dead_stream_name(channel)
        self._page_size = page_size

    async def entries(self) -> AsyncIterator[DeadLetter]:
        newest = cast(RawEntries, await self._redis.xrevrange(self._stream, count=1))
        if not newest:
            return
        start, end = "-", newest[0][0].decode()
        while page := await self._page(start, end):
            for entry_id, fields in page:
                yield _dead_letter(entry_id.decode(), fields)
            start = f"({page[-1][0].decode()}"

    async def _page(self, start: str, end: str) -> RawEntries:
        reply = await self._redis.xrange(self._stream, start, end, count=self._page_size)
        return cast(RawEntries, reply)

    async def move(self, letter: DeadLetter, stream: str) -> None:
        async with self._redis.pipeline(transaction=True) as pipeline:
            pipeline.xadd(
                stream, {EVENT_FIELD: letter.event}, maxlen=STREAM_MAXLEN, approximate=True
            )
            pipeline.xdel(self._stream, letter.id)
            await pipeline.execute()


@dataclass(frozen=True)
class Kept:
    id: str
    error: str


@dataclass(frozen=True)
class Replay:
    sent: int
    kept: tuple[Kept, ...]


async def replay(letters: DeadLetters, channel: Channel) -> Replay:
    """Send back every event that now satisfies the contract of the channel."""
    sent, kept = 0, []
    async for letter in letters.entries():
        try:
            event = event_from_json(channel, letter.event)
        except ValidationError as error:
            kept.append(Kept(letter.id, _summary(error)))
            continue
        partition = partition_of(event.data.vehicle_id)
        await letters.move(letter, stream_name(channel, partition))
        sent += 1
    return Replay(sent, tuple(kept))


def _summary(error: ValidationError) -> str:
    """One line per entry, so that the report of a large stream stays readable."""
    first = error.errors()[0]
    where = ".".join(str(part) for part in first["loc"]) or "event"
    return f"{where}: {first['msg']}"


def _dead_letter(entry_id: str, fields: dict[bytes, bytes]) -> DeadLetter:
    return DeadLetter(
        entry_id,
        fields.get(b"partition", b"").decode(errors="replace"),
        fields.get(b"reason", b"").decode(errors="replace"),
        fields.get(EVENT_FIELD.encode(), b""),
    )


async def _list(letters: DeadLetters, channel: Channel) -> int:
    async for letter in letters.entries():
        print(letter.to_json())
    return EXIT_OK


async def _replay(letters: DeadLetters, channel: Channel) -> int:
    result = await replay(letters, channel)
    for kept in result.kept:
        print(f"kept {kept.id}: {kept.error}", file=sys.stderr)
    print(f"replayed {result.sent}, kept {len(result.kept)}")
    return EXIT_KEPT if result.kept else EXIT_OK


_COMMANDS = {
    "list": (_list, "print one JSON object per entry: id, partition, reason and event"),
    "replay": (_replay, "send the events back to the channel, each to its vehicle's partition"),
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m yaviene_platform.dead_letters",
        description="Inspect and replay events that were set aside because nobody could read them.",
        epilog=_EXIT_CODES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    for name, (_, description) in _COMMANDS.items():
        command = commands.add_parser(name, help=description, description=description)
        command.add_argument("channel", type=Channel, choices=list(Channel), help="source channel")
    return parser


async def _run(url: str, command: str, channel: Channel) -> int:
    action, _ = _COMMANDS[command]
    async with Redis.from_url(url) as redis:
        return await action(RedisDeadLetters(redis, channel), channel)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    arguments = parser.parse_args(argv)
    url = os.environ.get("REDIS_URL")
    if not url:
        parser.error("set REDIS_URL, for example redis://localhost:6379/0")
    try:
        return asyncio.run(_run(url, arguments.command, arguments.channel))
    except RedisError as error:
        print(f"Redis failed: {error}", file=sys.stderr)
        return EXIT_UNAVAILABLE


if __name__ == "__main__":
    sys.exit(main())
