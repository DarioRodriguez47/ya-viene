import logging

from yaviene_platform.clock import Clock

from ingestion.application.ports import BacklogProbe
from ingestion.domain.errors import QueueUnavailableError

REFRESH_SECONDS = 1.0

_logger = logging.getLogger(__name__)


class BacklogMonitor:
    """Keeps a recent measure of the backlog, so that no request has to wait for one."""

    def __init__(self, probe: BacklogProbe, limit: int, clock: Clock) -> None:
        self._probe = probe
        self._limit = limit
        self._clock = clock
        self._backlog = 0

    @property
    def saturated(self) -> bool:
        return self._backlog > self._limit

    async def refresh(self) -> None:
        try:
            self._backlog = await self._probe.backlog()
        except QueueUnavailableError:
            # The last measure stands: while the queue is down publishing fails anyway.
            _logger.warning("cannot measure the backlog", exc_info=True)

    async def run(self) -> None:
        """Refresh until cancelled."""
        while True:
            await self._clock.sleep(REFRESH_SECONDS)
            await self.refresh()
