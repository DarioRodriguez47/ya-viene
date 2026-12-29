import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import pytest
from jsonschema import Draft202012Validator, FormatChecker
from simulator.application.report_fleet import Pace, ReportFleet
from simulator.domain.fleet import create_fleet
from simulator.domain.signal import SignalRates
from simulator.infrastructure.ingestion import IngestionClient
from simulator.infrastructure.routes import driven_line
from yaviene_platform.contracts import Direction
from yaviene_platform.network import Line, LineDirection, Stop
from yaviene_platform.testing import FakeClock

SCHEMA_FILE = Path(__file__).parents[5] / "contracts" / "events" / "position-reported.schema.json"
CLEAN = SignalRates(noise_meters=0, loss=0, late=0, duplicate=0)
# Two points about 1.1 km apart, as (longitude, latitude).
SOUTH, NORTH = (-78.5, -0.21), (-78.5, -0.20)

type Answer = Callable[[], httpx.Response]


def accepted() -> httpx.Response:
    return httpx.Response(202, json={"accepted": 1, "rejected": []})


def busy() -> httpx.Response:
    return httpx.Response(503, headers={"Retry-After": "2"})


def wrong_key() -> httpx.Response:
    return httpx.Response(401)


def down() -> httpx.Response:
    raise httpx.ConnectError("connection refused")


def stop(name: str, progress: float) -> Stop:
    return Stop(name, name, -0.2, -78.5, progress)


def direction(way: Direction) -> LineDirection:
    path = (SOUTH, NORTH) if way is Direction.NORTHBOUND else (NORTH, SOUTH)
    stops = (stop("first", 0), stop("middle", 500), stop("last", 1000))
    return LineDirection(way, 1000, path, stops)


LINE = Line(
    "trole-c1",
    "C1",
    "Trole",
    "trolebus",
    "South",
    "North",
    (direction(Direction.SOUTHBOUND), direction(Direction.NORTHBOUND)),
)


@dataclass
class Ingestion:
    """Answers from the script, then accepts; remembers when and what it was sent."""

    clock: FakeClock
    script: list[Answer] = field(default_factory=list)
    seconds: list[float] = field(default_factory=list)
    requests: list[httpx.Request] = field(default_factory=list)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.seconds.append((self.clock.now() - FakeClock().now()).total_seconds())
        self.requests.append(request)
        return self.script.pop(0)() if self.script else accepted()

    def batches(self) -> list[list[dict[str, str]]]:
        return [json.loads(request.content)["positions"] for request in self.requests]


@dataclass
class Simulation:
    clock: FakeClock
    ingestion: Ingestion
    subject: ReportFleet

    async def periods(self, count: int, seconds: float = 2.0) -> None:
        for _ in range(count):
            await self.subject.step()
            self.clock.advance(seconds)


def simulation(
    *script: Answer,
    pace: Pace | None = None,
    buses: int = 2,
    rates: SignalRates = CLEAN,
    seed: int = 1,
) -> Simulation:
    clock = FakeClock()
    ingestion = Ingestion(clock, list(script))
    client = httpx.AsyncClient(
        base_url="http://ingestion:8000", transport=httpx.MockTransport(ingestion.handle)
    )
    fleet = create_fleet([driven_line(LINE)], rates, seed, clock, buses)
    subject = ReportFleet(fleet, IngestionClient(client, "secret"), clock, pace or Pace())
    return Simulation(clock, ingestion, subject)


async def test_posts_reports_that_satisfy_the_contract() -> None:
    run = simulation(rates=SignalRates(noise_meters=8, loss=0, late=0, duplicate=0))

    await run.periods(3)

    request = run.ingestion.requests[0]
    schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    assert str(request.url) == "http://ingestion:8000/v1/positions"
    assert request.headers["X-Device-Key"] == "secret"
    assert [len(batch) for batch in run.ingestion.batches()] == [4, 4, 4]
    for batch in run.ingestion.batches():
        for position in batch:
            validator.validate(position)


async def test_same_seed_and_clock_post_the_same_reports() -> None:
    rates = SignalRates(noise_meters=8, loss=0.1, late=0.1, duplicate=0.1)
    first, second = simulation(rates=rates, seed=7), simulation(rates=rates, seed=7)

    await first.periods(50)
    await second.periods(50)

    assert first.ingestion.batches() == second.ingestion.batches()


async def test_next_attempt_after_503_waits_retry_after() -> None:
    run = simulation(busy, pace=Pace(first_backoff_seconds=0.1))

    await run.periods(5, seconds=0.5)

    assert run.ingestion.seconds == [0, 2]
    refused, retried = run.ingestion.batches()
    assert retried[: len(refused)] == refused
    assert len(retried) == 5 * len(refused)


async def test_oldest_reports_are_dropped_while_ingestion_is_away() -> None:
    run = simulation(down, down, down, pace=Pace(queue_capacity=6))

    await run.periods(4)

    refused, *_, delivered = run.ingestion.batches()
    assert len(delivered) == 6
    assert delivered[0]["recordedAt"] > refused[-1]["recordedAt"]


async def test_network_errors_back_off_and_recover() -> None:
    run = simulation(down, down, down, down, pace=Pace(max_backoff_seconds=4))

    await run.periods(14, seconds=1)

    assert run.ingestion.seconds == [0, 1, 3, 7, 11, 12, 13]


async def test_wrong_key_is_logged_as_an_error(caplog: pytest.LogCaptureFixture) -> None:
    run = simulation(wrong_key)

    await run.periods(1)

    errors = [record for record in caplog.records if record.levelno == logging.ERROR]
    assert len(errors) == 1
    assert "DEVICE_KEY" in errors[0].getMessage()


async def test_malformed_batch_is_not_sent_again() -> None:
    run = simulation(lambda: httpx.Response(422))

    await run.periods(2)

    assert [len(batch) for batch in run.ingestion.batches()] == [4, 4]


async def test_refused_positions_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    rejected = [{"index": 0, "reason": "too old"}]
    run = simulation(lambda: httpx.Response(202, json={"accepted": 3, "rejected": rejected}))

    await run.periods(1)

    assert "too old" in caplog.text


async def test_large_fleets_are_split_into_contract_sized_batches() -> None:
    run = simulation(buses=300)

    await run.periods(1)

    assert [len(batch) for batch in run.ingestion.batches()] == [500, 100]


async def test_runs_in_real_time_one_report_every_two_seconds() -> None:
    class EnoughError(Exception):
        pass

    def stop_here() -> httpx.Response:
        raise EnoughError

    run = simulation(accepted, accepted, stop_here)

    with pytest.raises(EnoughError):
        await run.subject.run()

    assert run.ingestion.seconds == [0, 2, 4]


def test_stops_follow_our_path_and_terminals_are_not_repeated() -> None:
    route = driven_line(LINE).outbound

    assert route.direction is Direction.NORTHBOUND
    assert route.halts == pytest.approx((route.path.length_meters / 2, route.path.length_meters))
