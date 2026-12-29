from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from tracking.application.line_paths import line_paths
from tracking.application.ports import Movement, Received
from tracking.application.track_positions import TrackPositions
from tracking.domain.policy import TrackingPolicy
from tracking.domain.tracker import TripTracker
from tracking.domain.values import Direction, LastPosition, PositionReport, Reason, Trip
from yaviene_platform.contracts import Direction as WireDirection
from yaviene_platform.geo import GeoPoint, shifted
from yaviene_platform.network import Line, LineDirection
from yaviene_platform.testing import FakeClock

ORIGIN = GeoPoint(-0.2, -78.5)
END = shifted(ORIGIN, 0, 2000)
START = datetime(2026, 1, 1, tzinfo=UTC)
TRIP = Trip(UUID(int=1), "trole-c1", Direction.NORTHBOUND)
LINE = Line(
    id="trole-c1",
    code="C1",
    name="Trole",
    system="trolebus",
    south_terminal="South",
    north_terminal="North",
    directions=(
        LineDirection(
            WireDirection.NORTHBOUND,
            2000,
            ((ORIGIN.longitude, ORIGIN.latitude), (END.longitude, END.latitude)),
            (),
        ),
    ),
)


class Journal:
    """All three ports, remembering what happened in order."""

    def __init__(self) -> None:
        self.stored: dict[str, LastPosition] = {}
        self.published: list[Movement] = []
        self.ignored: list[Reason] = []
        self.calls: list[str] = []
        self.publish_error: Exception | None = None

    async def load(self, vehicle_ids: Collection[str]) -> Mapping[str, LastPosition]:
        self.calls.append("load")
        return {key: value for key, value in self.stored.items() if key in vehicle_ids}

    async def save(self, positions: Mapping[str, LastPosition]) -> None:
        self.calls.append("save")
        self.stored.update(positions)

    async def publish(self, movements: Sequence[Movement]) -> None:
        if self.publish_error:
            raise self.publish_error
        self.calls.append("publish")
        self.published.extend(movements)

    def add(self, reason: Reason) -> None:
        self.ignored.append(reason)


def use_case(journal: Journal) -> TrackPositions:
    policy = TrackingPolicy()
    tracker = TripTracker(line_paths([LINE], policy), FakeClock(START), policy)
    return TrackPositions(tracker, journal, journal, journal)


def received(seconds: int, north: float, vehicle: str = "BUS-001") -> Received:
    recorded_at = START + timedelta(seconds=seconds - 100)
    point = shifted(ORIGIN, 0, north)
    return Received(PositionReport(vehicle, TRIP, recorded_at, point, 30), f"trace-{seconds}")


async def test_a_batch_loads_once_then_publishes_before_saving() -> None:
    journal = Journal()

    await use_case(journal).execute([received(1, 100), received(3, 120, "BUS-002")])

    assert journal.calls == ["load", "publish", "save"]
    assert [movement.traceparent for movement in journal.published] == ["trace-1", "trace-3"]


async def test_the_state_advances_inside_a_batch() -> None:
    journal = Journal()
    batch = [received(2, 500), received(2, 500), received(1, 400), received(4, 490)]

    await use_case(journal).execute(batch)

    progress = [movement.moved.progress_meters for movement in journal.published]
    assert progress == pytest.approx([500, 500], abs=0.5)
    assert journal.ignored == [Reason.STALE, Reason.STALE]
    assert journal.stored["BUS-001"].recorded_at == received(4, 0).report.recorded_at


async def test_nothing_is_saved_or_counted_when_publishing_fails() -> None:
    journal = Journal()
    journal.publish_error = ConnectionError("redis is gone")

    with pytest.raises(ConnectionError):
        await use_case(journal).execute([received(1, 100), received(1, 100)])

    assert journal.stored == {}
    assert journal.ignored == []
