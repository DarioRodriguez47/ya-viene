from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from tracking.domain.values import LastPosition, Moved, PositionReport, Reason


@dataclass(frozen=True, slots=True)
class Received:
    report: PositionReport
    traceparent: str | None = None


@dataclass(frozen=True, slots=True)
class Movement:
    moved: Moved
    traceparent: str | None = None
    """Of the report that caused it, so one trace follows the position."""


class PositionStore(Protocol):
    async def load(self, vehicle_ids: Collection[str]) -> Mapping[str, LastPosition]: ...

    async def save(self, positions: Mapping[str, LastPosition]) -> None:
        """Keep the newest position of each vehicle; an older one never replaces it."""


class MovementPublisher(Protocol):
    async def publish(self, movements: Sequence[Movement]) -> None: ...


class IgnoredCounter(Protocol):
    def add(self, reason: Reason) -> None: ...
