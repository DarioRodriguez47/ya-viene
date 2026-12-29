from collections.abc import Mapping

from yaviene_platform.geo import Projection

from tracking.domain.clock import Clock
from tracking.domain.line_path import LinePath, SearchWindow
from tracking.domain.policy import TrackingPolicy
from tracking.domain.rules import FutureRule, OffRouteRule, ReportRule, StaleRule
from tracking.domain.values import (
    Direction,
    Ignored,
    LastPosition,
    Moved,
    PositionReport,
    Reason,
)

type LinePaths = Mapping[tuple[str, Direction], LinePath]


class TripTracker:
    def __init__(self, paths: LinePaths, clock: Clock, policy: TrackingPolicy) -> None:
        self._paths = paths
        self._policy = policy
        self._report_rules: tuple[ReportRule, ...] = (
            StaleRule(),
            FutureRule(clock, policy.future_tolerance),
        )
        self._off_route = OffRouteRule(policy.off_route_meters)

    def advance(self, last: LastPosition | None, report: PositionReport) -> Moved | Ignored:
        for rule in self._report_rules:
            if reason := rule.reject(last, report):
                return Ignored(reason)
        path = self._paths.get((report.trip.line_id, report.trip.direction))
        if path is None:
            return Ignored(Reason.UNKNOWN_LINE)
        same_trip = last if last and last.trip == report.trip else None
        snapped = self._snap(path, same_trip, report)
        if reason := self._off_route.reject(snapped):
            return Ignored(reason)
        floor = same_trip.progress_meters if same_trip else 0.0
        progress = max(floor, snapped.progress_meters)
        return Moved(report, path.point_at(progress), progress, snapped.offset_meters)

    def _snap(
        self, path: LinePath, last: LastPosition | None, report: PositionReport
    ) -> Projection:
        if last is None:
            return path.project(report.point)
        elapsed = (report.recorded_at - last.recorded_at).total_seconds()
        margin = self._policy.window_margin_meters
        reachable = last.progress_meters + self._policy.max_speed_mps * elapsed
        window = SearchWindow(last.progress_meters - margin, reachable + margin)
        return path.project(report.point, window)
