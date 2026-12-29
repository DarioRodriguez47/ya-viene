from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from random import Random
from uuid import UUID

import pytest
from simulator.domain.bus import Dwell, Service, VirtualBus
from simulator.domain.fleet import Line, create_fleet
from simulator.domain.signal import SignalImpairments, SignalRates
from simulator.domain.speed import CongestedSpeedProfile
from simulator.domain.values import Direction, PositionReport, Route
from yaviene_platform.geo import GeoPoint, Polyline, shifted

ORIGIN = GeoPoint(-0.2, -78.5)
START = datetime(2026, 1, 1, 12, tzinfo=UTC)
CLEAN = SignalRates(noise_meters=0, loss=0, late=0, duplicate=0)


def route(direction: Direction, stops: tuple[float, ...] = (100.0,)) -> Route:
    ends = [ORIGIN, shifted(ORIGIN, 0, 200)]
    ordered = ends if direction is Direction.NORTHBOUND else ends[::-1]
    return Route("trole-c1", direction, Polyline(ordered), stops)


LINE = Line(route(Direction.NORTHBOUND), route(Direction.SOUTHBOUND))


class TickingClock:
    def __init__(self) -> None:
        self.instant = START

    def now(self) -> datetime:
        return self.instant

    def pass_seconds(self, seconds: float) -> "TickingClock":
        self.instant += timedelta(seconds=seconds)
        return self


@dataclass(frozen=True, slots=True)
class ConstantSpeed:
    mps: float

    def speed_mps(self, progress_meters: float, at: datetime) -> float:
        return self.mps


def bus(clock: TickingClock) -> VirtualBus:
    """10 m/s, 5 s at every halt, over 200 m with a stop half way."""
    speed = ConstantSpeed(10)
    services = (Service(LINE.outbound, speed), Service(LINE.inbound, speed))
    return VirtualBus("BUS-001", services, Random(1), clock, dwell=Dwell(5, 5))


def progress(report: PositionReport) -> float:
    return LINE.outbound.path.nearest(report.point).progress_meters


def test_bus_drives_and_dwells_at_stops() -> None:
    clock = TickingClock()
    subject = bus(clock)

    moving = subject.advance(clock.pass_seconds(4))
    standing = subject.advance(clock.pass_seconds(8))
    leaving = subject.advance(clock.pass_seconds(5))

    assert progress(moving) == pytest.approx(40, abs=0.1)
    assert moving.speed_kmh == pytest.approx(36)
    assert progress(standing) == pytest.approx(100, abs=0.1)
    assert standing.speed_kmh == 0
    assert progress(leaving) == pytest.approx(120, abs=0.1)


def test_finished_trip_continues_in_the_opposite_direction() -> None:
    clock = TickingClock()
    subject = bus(clock)

    arrived = subject.advance(clock.pass_seconds(26))
    returning = subject.advance(clock.pass_seconds(6))

    assert arrived.direction is Direction.NORTHBOUND
    assert returning.direction is Direction.SOUTHBOUND
    assert returning.trip_id != arrived.trip_id
    assert returning.trip_id.version == 4
    assert progress(returning) == pytest.approx(180, abs=0.1)


def test_speed_varies_by_stretch_and_over_time() -> None:
    profile = CongestedSpeedProfile.for_length(1000, Random(1))
    later = START + timedelta(minutes=10)

    assert len(profile.stretches) == 4
    assert profile.speed_mps(0, START) != profile.speed_mps(600, START)
    assert profile.speed_mps(0, START) != profile.speed_mps(0, later)
    assert profile.speed_mps(1000, START) == profile.speed_mps(999, START)


def run(seed: int) -> list[PositionReport]:
    clock = TickingClock()
    rates = SignalRates(noise_meters=8, loss=0.1, late=0.1, duplicate=0.1)
    fleet = create_fleet([LINE], rates, seed, clock)
    return [report for _ in range(100) for report in fleet.tick(clock.pass_seconds(2))]


def test_same_seed_and_clock_give_the_same_reports() -> None:
    assert run(7) == run(7)


def test_different_seeds_give_different_reports() -> None:
    assert run(7) != run(8)


def test_a_restart_with_the_same_seed_starts_new_trips() -> None:
    clock = TickingClock()
    before = create_fleet([LINE], CLEAN, 1, clock).tick(clock)
    clock.pass_seconds(60)

    after = create_fleet([LINE], CLEAN, 1, clock).tick(clock)

    assert not {report.trip_id for report in before} & {report.trip_id for report in after}


def test_fleet_has_eight_buses_in_each_direction() -> None:
    clock = TickingClock()

    reports = create_fleet([LINE], CLEAN, 1, clock).tick(clock)

    assert len({report.vehicle_id for report in reports}) == 16
    assert [report.direction for report in reports].count(Direction.NORTHBOUND) == 8
    assert progress(reports[4]) == pytest.approx(100, abs=0.1)


def sample(second: int) -> PositionReport:
    at = START + timedelta(seconds=second)
    return PositionReport("BUS-001", UUID(int=1), "trole-c1", Direction.NORTHBOUND, at, ORIGIN, 20)


def impaired(rates: SignalRates) -> list[list[int]]:
    """Seconds of the reports that arrive after each of three sends."""
    signal = SignalImpairments(rates, Random(1))
    return [
        [report.recorded_at.second for report in signal.apply(sample(second))]
        for second in (1, 2, 3)
    ]


@pytest.mark.parametrize(
    ("rates", "arrivals"),
    [
        (CLEAN, [[1], [2], [3]]),
        (SignalRates(0, loss=1, late=0, duplicate=0), [[], [], []]),
        (SignalRates(0, loss=0, late=1, duplicate=0), [[], [1], [2]]),
        (SignalRates(0, loss=0, late=0, duplicate=1), [[1, 1], [2, 2], [3, 3]]),
    ],
)
def test_impairments_follow_their_rates(rates: SignalRates, arrivals: list[list[int]]) -> None:
    assert impaired(rates) == arrivals


def test_late_report_arrives_after_a_newer_one() -> None:
    signal = SignalImpairments(SignalRates(0, loss=0, late=0.5, duplicate=0), Random(3))

    received = [r.recorded_at for s in range(50) for r in signal.apply(sample(s))]

    assert received != sorted(received)


def test_noise_moves_the_position_by_about_the_configured_metres() -> None:
    signal = SignalImpairments(SignalRates(8, loss=0, late=0, duplicate=0), Random(1))
    path = LINE.outbound.path

    offsets = [path.nearest(signal.apply(sample(0))[0].point).offset_meters for _ in range(500)]

    assert 4 < sum(offsets) / len(offsets) < 12


@pytest.mark.parametrize(("loss", "late"), [(-0.1, 0.0), (0.7, 0.7)])
def test_impossible_rates_are_refused(loss: float, late: float) -> None:
    with pytest.raises(ValueError, match="rates"):
        SignalRates(0, loss=loss, late=late, duplicate=0)
