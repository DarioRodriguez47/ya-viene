from opentelemetry.metrics import Meter

POSITIONS_COUNTER = "ingestion.positions"


class PositionCounter:
    def __init__(self, meter: Meter) -> None:
        self._counter = meter.create_counter(POSITIONS_COUNTER, unit="{position}")
        # A series that exists from the start reads as zero instead of as missing data.
        self.add(accepted=0, rejected=0)

    def add(self, *, accepted: int, rejected: int) -> None:
        self._counter.add(accepted, {"outcome": "accepted"})
        self._counter.add(rejected, {"outcome": "rejected"})
