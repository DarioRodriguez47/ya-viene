from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True, slots=True)
class TrackingPolicy:
    off_route_meters: float = 150.0
    future_tolerance: timedelta = timedelta(seconds=30)
    max_speed_mps: float = 120 / 3.6
    # How far past the reachable distance to search; wide margins let noise jump a terminal loop.
    window_margin_meters: float = 50.0
    # Spots at least this far apart along the path are different places, not the same stretch.
    rival_distance_meters: float = 100.0
    # A less advanced spot wins unless it is this much farther from the report.
    tie_margin_meters: float = 45.0
