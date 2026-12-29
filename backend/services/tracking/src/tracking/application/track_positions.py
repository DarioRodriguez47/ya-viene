from collections.abc import Sequence

from tracking.application.ports import (
    IgnoredCounter,
    Movement,
    MovementPublisher,
    PositionStore,
    Received,
)
from tracking.domain.tracker import TripTracker
from tracking.domain.values import Ignored, LastPosition, Reason


class TrackPositions:
    def __init__(
        self,
        tracker: TripTracker,
        store: PositionStore,
        publisher: MovementPublisher,
        ignored: IgnoredCounter,
    ) -> None:
        self._tracker = tracker
        self._store = store
        self._publisher = publisher
        self._ignored = ignored

    async def execute(self, batch: Sequence[Received]) -> None:
        stored = await self._store.load({received.report.vehicle_id for received in batch})
        advanced: dict[str, LastPosition] = {}
        movements: list[Movement] = []
        reasons: list[Reason] = []
        for received in batch:
            vehicle_id = received.report.vehicle_id
            last = advanced.get(vehicle_id) or stored.get(vehicle_id)
            outcome = self._tracker.advance(last, received.report)
            if isinstance(outcome, Ignored):
                reasons.append(outcome.reason)
                continue
            advanced[vehicle_id] = outcome.last_position
            movements.append(Movement(outcome, received.traceparent))
        # Publishing first means a crash repeats the event instead of losing it (ADR 3).
        await self._publisher.publish(movements)
        await self._store.save(advanced)
        # Counted last, so a retried batch is not counted twice.
        for reason in reasons:
            self._ignored.add(reason)
