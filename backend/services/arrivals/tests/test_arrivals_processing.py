"""From movements to published predictions and saved changes, without infrastructure."""

import asyncio
from datetime import timedelta
from uuid import UUID

import pytest
from arrivals import main
from arrivals.application.process_movements import ProcessMovements
from arrivals.domain.model import ArrivalModel
from arrivals.entrypoints.stream import ModelOutOfSyncError, MovementHandler
from arrivals_builders import ROUTE, at
from arrivals_fakes import MemoryPublisher, MemoryStore, moved
from yaviene_platform.testing import FakeClock


class Service:
    def __init__(self) -> None:
        self.journal: list[str] = []
        self.store = MemoryStore(self.journal)
        self.publisher = MemoryPublisher(self.journal)
        self.clock = FakeClock(at(0))
        self.failures: list[BaseException | None] = []
        process = ProcessMovements(ArrivalModel([ROUTE]), self.store, self.publisher, self.clock)
        self.handler = MovementHandler(process, self.failures.append)

    @property
    def published_ids(self) -> list[str]:
        return [event.id for event in self.publisher.events]


@pytest.fixture
def service() -> Service:
    return Service()


async def test_a_batch_is_published_and_only_then_saved(service: Service) -> None:
    await service.handler.handle([moved(0, 100), moved(10, 150, vehicle="BUS-002")])

    assert service.journal == ["publish", "save"]
    assert set(service.store.saved[0].trips) == {"BUS-001", "BUS-002"}


async def test_the_event_keeps_the_trace_and_has_a_deterministic_id(service: Service) -> None:
    source = moved(4, 100).model_copy(update={"traceparent": "00-" + "a" * 32 + "-" + "b" * 16})

    await service.handler.handle([source])

    (event,) = service.publisher.events
    assert event.traceparent == source.traceparent
    assert event.id == f"arrivals:BUS-001:{int(at(4).timestamp() * 1000)}"
    assert event.data.based_on == at(4)
    assert [arrival.stop_id for arrival in event.data.arrivals] == ["s1", "s2", "s3"]


async def test_it_publishes_every_five_seconds_or_on_crossing_a_stop(service: Service) -> None:
    for seconds, meters in [(0, 400), (4, 420), (5, 430), (7, 510), (9, 520)]:
        await service.handler.handle([moved(seconds, meters)])

    assert [event.data.based_on for event in service.publisher.events] == [at(0), at(5), at(7)]
    # Unpublished movements still move the vehicle.
    assert service.store.saved[1].trips["BUS-001"].progress_meters == 420


async def test_only_published_first_predictions_are_saved(service: Service) -> None:
    await service.handler.handle([moved(0, 100)])
    await service.handler.handle([moved(2, 120)])
    await service.handler.handle([moved(10, 150)])

    first, unpublished, later = (changes.records for changes in service.store.saved)
    assert len(first) == 3
    assert unpublished == later == []


async def test_a_redelivered_movement_changes_nothing(service: Service) -> None:
    batch = [moved(0, 400), moved(20, 600)]
    await service.handler.handle(batch)
    before = list(service.journal)

    await service.handler.handle(batch)

    assert service.journal == before


async def test_an_unknown_line_does_not_hold_back_the_others(service: Service) -> None:
    await service.handler.handle(
        [moved(0, 100, line="ghost"), moved(0, 100, vehicle="BUS-002", trip=UUID(int=2))]
    )

    assert [event.data.vehicle_id for event in service.publisher.events] == ["BUS-002"]
    assert service.failures == []


async def test_saved_predictions_expire_after_a_day(service: Service) -> None:
    await service.handler.handle([moved(0, 100)])

    assert service.store.expirations == [at(0) - timedelta(hours=24)]


@pytest.mark.parametrize("broken", ["publisher", "store"])
async def test_a_failure_stops_the_instance(service: Service, broken: str) -> None:
    error = ConnectionError("down")
    getattr(service, broken).failure = error

    with pytest.raises(ConnectionError):
        await service.handler.handle([moved(0, 100)])
    getattr(service, broken).failure = None
    with pytest.raises(ModelOutOfSyncError):
        await service.handler.handle([moved(10, 150)])

    assert service.failures == [error]
    assert service.store.saved == []


async def test_nothing_is_saved_when_publishing_fails(service: Service) -> None:
    service.publisher.failure = ConnectionError("down")

    with pytest.raises(ConnectionError):
        await service.handler.handle([moved(0, 100)])

    assert service.journal == []


class SlowPublisher(MemoryPublisher):
    def __init__(self, journal: list[str]) -> None:
        super().__init__(journal)
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def publish(self, *args: object) -> None:  # type: ignore[override]
        self.started.set()
        await self.release.wait()
        self.journal.append("publish")


def slow_handler() -> tuple[MovementHandler, SlowPublisher, list[BaseException | None]]:
    journal: list[str] = []
    publisher = SlowPublisher(journal)
    failures: list[BaseException | None] = []
    process = ProcessMovements(
        ArrivalModel([ROUTE]), MemoryStore(journal), publisher, FakeClock(at(0))
    )
    return MovementHandler(process, failures.append), publisher, failures


async def test_partitions_take_turns_on_the_shared_model() -> None:
    handler, publisher, _ = slow_handler()
    first = asyncio.create_task(handler.handle([moved(0, 100)]))
    await publisher.started.wait()
    second = asyncio.create_task(handler.handle([moved(0, 100, vehicle="BUS-002")]))
    await asyncio.sleep(0)

    publisher.release.set()
    await asyncio.gather(first, second)

    assert publisher.journal == ["publish", "save", "publish", "save"]


async def test_a_batch_cancelled_halfway_stops_the_instance() -> None:
    handler, publisher, failures = slow_handler()
    batch = asyncio.create_task(handler.handle([moved(0, 100)]))
    await publisher.started.wait()

    batch.cancel()
    await asyncio.gather(batch, return_exceptions=True)

    assert [type(error) for error in failures] == [asyncio.CancelledError]


def test_giving_up_ends_the_process(monkeypatch: pytest.MonkeyPatch) -> None:
    codes: list[int] = []
    monkeypatch.setattr(main.os, "_exit", codes.append)
    monkeypatch.setattr(main.logging, "shutdown", lambda: None)

    main.exit_process(RuntimeError("database is down"))

    assert codes == [1]
