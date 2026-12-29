from collections.abc import Mapping

from arrivals.domain.horizon import Horizon

TARGET_COVERAGE = 0.8
STEP = 0.05
MIN_FACTOR = 0.5
MAX_FACTOR = 4.0


class Calibration:
    """Online quantile control of the range width, one factor per horizon.

    A miss widens by `STEP * 0.8` and a hit narrows by `STEP * 0.2`, so the factor only
    rests where 80 % of arrivals are hits, whatever the shape of the noise.
    """

    def __init__(self, factors: Mapping[Horizon, float] | None = None) -> None:
        self._factors = dict.fromkeys(Horizon, 1.0) | dict(factors or {})

    def factor(self, horizon: Horizon) -> float:
        return self._factors[horizon]

    def observe(self, horizon: Horizon, *, covered: bool) -> None:
        moved = self._factors[horizon] + STEP * (TARGET_COVERAGE - float(covered))
        self._factors[horizon] = min(MAX_FACTOR, max(MIN_FACTOR, moved))
