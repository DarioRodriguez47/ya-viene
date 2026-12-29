from collections.abc import Sequence
from typing import Protocol

from yaviene_platform.contracts import Event, PositionReported


class PositionQueue(Protocol):
    async def publish(self, events: Sequence[Event[PositionReported]]) -> None:
        """Raises QueueUnavailableError when the events could not be stored."""
        ...


class BacklogProbe(Protocol):
    async def backlog(self) -> int:
        """Positions queued and not yet processed.

        Raises QueueUnavailableError when it cannot be measured.
        """
        ...
