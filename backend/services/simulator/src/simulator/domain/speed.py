import math
from dataclasses import dataclass
from datetime import datetime
from random import Random
from typing import Protocol, Self

STRETCH_METERS = 250.0


class SpeedProfile(Protocol):
    def speed_mps(self, progress_meters: float, at: datetime) -> float: ...


@dataclass(frozen=True, slots=True)
class Stretch:
    """How fast a piece of road is, and where it is in its congestion cycle."""

    factor: float
    phase: float


@dataclass(frozen=True, slots=True)
class CongestedSpeedProfile:
    """Speed that differs by stretch of road and swings over time."""

    stretches: tuple[Stretch, ...]
    cruise_mps: float = 6.0
    cycle_seconds: float = 1800.0
    swing: float = 0.25

    @classmethod
    def for_length(cls, length_meters: float, rng: Random) -> Self:
        count = math.ceil(length_meters / STRETCH_METERS)
        return cls(
            tuple(Stretch(rng.uniform(0.6, 1.3), rng.uniform(0, math.tau)) for _ in range(count))
        )

    def speed_mps(self, progress_meters: float, at: datetime) -> float:
        index = min(int(progress_meters / STRETCH_METERS), len(self.stretches) - 1)
        stretch = self.stretches[index]
        angle = math.tau * at.timestamp() / self.cycle_seconds + stretch.phase
        return self.cruise_mps * stretch.factor * (1 + self.swing * math.sin(angle))
