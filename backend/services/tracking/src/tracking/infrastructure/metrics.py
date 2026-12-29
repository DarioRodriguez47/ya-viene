from opentelemetry.metrics import Meter

from tracking.domain.values import Reason

IGNORED_COUNTER = "tracking.positions.ignored"


class MeteredIgnoredCounter:
    def __init__(self, meter: Meter) -> None:
        self._counter = meter.create_counter(IGNORED_COUNTER, unit="{position}")

    def add(self, reason: Reason) -> None:
        self._counter.add(1, {"reason": reason.value})
