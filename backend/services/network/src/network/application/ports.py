from collections.abc import Sequence
from typing import Protocol

from yaviene_platform.network import Line

from network.domain.model import LineSummary, NearbyStop


class NetworkRepository(Protocol):
    async def list_lines(self) -> Sequence[LineSummary]: ...

    async def find_line(self, line_id: str) -> Line | None: ...

    async def nearby_stops(
        self, latitude: float, longitude: float, radius_meters: int, limit: int
    ) -> Sequence[NearbyStop]:
        """Stops within the radius, closest first."""
        ...
