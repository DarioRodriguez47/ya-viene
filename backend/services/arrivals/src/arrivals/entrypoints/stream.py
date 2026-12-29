import asyncio
from collections.abc import Callable, Sequence

from yaviene_platform.contracts import Event, VehicleMoved

from arrivals.application.process_movements import ProcessMovements

type OnFailure = Callable[[BaseException | None], None]


class ModelOutOfSyncError(Exception):
    """An earlier batch failed, so memory no longer matches the database."""

    def __init__(self) -> None:
        super().__init__("the model is ahead of the database; restart to reload it")


class MovementHandler:
    """Handles one batch at a time and gives up for good on the first failure (ADR 5).

    Partitions are consumed concurrently but share the statistics of each line: the lock
    keeps one batch from saving values that another is still changing.
    """

    def __init__(self, process: ProcessMovements, on_failure: OnFailure) -> None:
        self._process = process
        self._on_failure = on_failure
        self._lock = asyncio.Lock()
        self._failed = False

    async def handle(self, events: Sequence[Event[VehicleMoved]]) -> None:
        async with self._lock:
            if self._failed:
                raise ModelOutOfSyncError
            try:
                await self._process(events)
            # Cancellation halfway (a lost lease) loses the batch just like an error does.
            except BaseException as error:
                self._failed = True
                self._on_failure(error)
                raise
