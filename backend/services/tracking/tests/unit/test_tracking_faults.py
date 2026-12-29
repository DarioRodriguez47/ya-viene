import pytest
from redis.exceptions import ConnectionError as RedisConnectionError
from tracking.entrypoints.faults import FAULT_LIST, exit_on_fault
from yaviene_platform.testing import FakeClock


class TerminatedError(Exception):
    pass


class ScriptedRedis:
    def __init__(self, *replies: object) -> None:
        self._replies = list(replies)
        self.waited_on: list[list[str]] = []

    async def blpop(self, keys: list[str], **_: int) -> object:
        self.waited_on.append(keys)
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def terminate(code: int) -> None:
    raise TerminatedError(code)


async def test_waiting_survives_a_lost_redis_and_one_order_terminates() -> None:
    redis = ScriptedRedis(RedisConnectionError("down"), None, [FAULT_LIST, "1"])
    clock = FakeClock()

    with pytest.raises(TerminatedError, match="1"):
        await exit_on_fault(redis, clock, terminate)  # type: ignore[arg-type]

    assert redis.waited_on == [[FAULT_LIST]] * 3
    assert clock.sleeps == [1]
