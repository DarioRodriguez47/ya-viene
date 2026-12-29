"""What a real GPS link does to reports: noise, losses, delays and repeats."""

from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import accumulate
from random import Random

from yaviene_platform.geo import shifted

from simulator.domain.values import PositionReport

type _Delivery = Callable[[PositionReport], list[PositionReport]]


@dataclass(frozen=True, slots=True)
class SignalRates:
    noise_meters: float
    loss: float
    late: float
    duplicate: float

    def __post_init__(self) -> None:
        if min(self.loss, self.late, self.duplicate) < 0:
            raise ValueError("rates cannot be negative")
        if self.loss + self.late + self.duplicate > 1:
            raise ValueError("loss, late and duplicate rates cannot add up to more than 1")


class SignalImpairments:
    def __init__(self, rates: SignalRates, rng: Random) -> None:
        self._noise_meters = rates.noise_meters
        self._rng = rng
        self._held: dict[str, PositionReport] = {}
        self._thresholds = tuple(accumulate((rates.loss, rates.late, rates.duplicate)))
        self._deliveries: tuple[_Delivery, ...] = (
            self._lose,
            self._hold,
            self._repeat,
            self._send,
        )

    def apply(self, report: PositionReport) -> list[PositionReport]:
        """Return what arrives now; a held report follows the newer one, so it is late."""
        held = self._held.pop(report.vehicle_id, None)
        delivery = self._deliveries[bisect_right(self._thresholds, self._rng.random())]
        sent = delivery(self._noisy(report))
        return sent if held is None else [*sent, held]

    def _noisy(self, report: PositionReport) -> PositionReport:
        east = self._rng.gauss(0, self._noise_meters)
        north = self._rng.gauss(0, self._noise_meters)
        return replace(report, point=shifted(report.point, east, north))

    def _lose(self, report: PositionReport) -> list[PositionReport]:
        return []

    def _hold(self, report: PositionReport) -> list[PositionReport]:
        self._held[report.vehicle_id] = report
        return []

    def _repeat(self, report: PositionReport) -> list[PositionReport]:
        return [report, report]

    def _send(self, report: PositionReport) -> list[PositionReport]:
        return [report]
