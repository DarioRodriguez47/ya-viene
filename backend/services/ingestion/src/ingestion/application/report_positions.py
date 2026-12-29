from collections.abc import Sequence

from yaviene_platform.contracts import PositionReported, position_reported_event

from ingestion.application.backlog import BacklogMonitor
from ingestion.application.ports import PositionQueue
from ingestion.domain.errors import BacklogSaturatedError


class ReportPositions:
    def __init__(self, queue: PositionQueue, backlog: BacklogMonitor) -> None:
        self._queue = queue
        self._backlog = backlog

    async def __call__(self, positions: Sequence[PositionReported]) -> None:
        if self._backlog.saturated:
            raise BacklogSaturatedError
        await self._queue.publish([position_reported_event(position) for position in positions])
