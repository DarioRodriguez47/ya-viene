"""The controlled fault: one order on a Redis list kills exactly one worker."""

import logging
import os
from collections.abc import Callable

from redis.asyncio import Redis
from redis.exceptions import RedisError
from yaviene_platform.clock import Clock

FAULT_LIST = "faults:tracking"
# Below the socket timeout of the client, so a silent connection is noticed.
_WAIT_SECONDS = 1
_logger = logging.getLogger(__name__)


async def exit_on_fault(
    redis: Redis, clock: Clock, terminate: Callable[[int], object] = os._exit
) -> None:
    while True:
        try:
            order = await redis.blpop([FAULT_LIST], timeout=_WAIT_SECONDS)
        except RedisError:
            _logger.exception("cannot wait for faults, retrying")
            await clock.sleep(_WAIT_SECONDS)
            continue
        if order:
            _logger.warning("fault requested, exiting without cleanup")
            terminate(1)
