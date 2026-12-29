"""Each rule answers why a report must be ignored, or None to let it through."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from yaviene_platform.geo import Projection

from tracking.domain.clock import Clock
from tracking.domain.values import LastPosition, PositionReport, Reason


class ReportRule(Protocol):
    def reject(self, last: LastPosition | None, report: PositionReport) -> Reason | None: ...


class StaleRule:
    def reject(self, last: LastPosition | None, report: PositionReport) -> Reason | None:
        if last is None or report.recorded_at > last.recorded_at:
            return None
        return Reason.STALE


@dataclass(frozen=True, slots=True)
class FutureRule:
    clock: Clock
    tolerance: timedelta

    def reject(self, last: LastPosition | None, report: PositionReport) -> Reason | None:
        if report.recorded_at - self.clock.now() <= self.tolerance:
            return None
        return Reason.FUTURE


@dataclass(frozen=True, slots=True)
class OffRouteRule:
    """Judges the projection, so it runs after the cheaper report rules."""

    limit_meters: float

    def reject(self, snapped: Projection) -> Reason | None:
        if snapped.offset_meters <= self.limit_meters:
            return None
        return Reason.OFF_ROUTE
