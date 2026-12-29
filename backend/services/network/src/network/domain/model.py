"""What the service answers with, beyond the lines shared by the platform."""

from dataclasses import dataclass

from yaviene_platform.contracts import Direction
from yaviene_platform.network import Stop


@dataclass(frozen=True)
class LineSummary:
    id: str
    code: str
    name: str
    system: str
    south_terminal: str
    north_terminal: str


@dataclass(frozen=True)
class NearbyStop:
    stop: Stop
    line_id: str
    direction: Direction
    distance_meters: float


class LineNotFoundError(Exception):
    def __init__(self, line_id: str) -> None:
        super().__init__(f"there is no line {line_id!r}")
