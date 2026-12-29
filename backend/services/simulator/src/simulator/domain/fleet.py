from collections.abc import Sequence
from dataclasses import dataclass
from random import Random

from simulator.domain.bus import Service, VirtualBus
from simulator.domain.clock import Clock
from simulator.domain.signal import SignalImpairments, SignalRates
from simulator.domain.speed import CongestedSpeedProfile
from simulator.domain.values import PositionReport, Route


@dataclass(frozen=True, slots=True)
class Line:
    outbound: Route
    inbound: Route


class Fleet:
    def __init__(self, buses: Sequence[VirtualBus], signal: SignalImpairments) -> None:
        self._buses = tuple(buses)
        self._signal = signal

    def tick(self, clock: Clock) -> list[PositionReport]:
        return [
            received for bus in self._buses for received in self._signal.apply(bus.advance(clock))
        ]


def create_fleet(
    lines: Sequence[Line],
    rates: SignalRates,
    seed: int,
    clock: Clock,
    buses_per_direction: int = 8,
) -> Fleet:
    """Spread the buses evenly along both directions of every line."""
    buses = [
        bus
        for line in lines
        for services in _both_ways(line, seed)
        for bus in _buses_on(services, seed, clock, buses_per_direction)
    ]
    return Fleet(buses, SignalImpairments(rates, Random(f"{seed}:signal")))


def _both_ways(line: Line, seed: int) -> tuple[tuple[Service, Service], ...]:
    outbound, inbound = (_service(route, seed) for route in (line.outbound, line.inbound))
    return (outbound, inbound), (inbound, outbound)


def _service(route: Route, seed: int) -> Service:
    rng = Random(f"{seed}:road:{route.line_id}:{route.direction}")
    return Service(route, CongestedSpeedProfile.for_length(route.path.length_meters, rng))


def _buses_on(
    services: tuple[Service, Service], seed: int, clock: Clock, count: int
) -> list[VirtualBus]:
    route = services[0].route
    spacing = route.path.length_meters / count
    ids = (f"{route.line_id[:16]}-{route.direction[0]}{n:02}".upper() for n in range(count))
    return [
        VirtualBus(vehicle_id, services, Random(f"{seed}:{vehicle_id}"), clock, n * spacing)
        for n, vehicle_id in enumerate(ids)
    ]
