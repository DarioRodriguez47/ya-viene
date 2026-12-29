from collections.abc import Sequence

from yaviene_platform.network import Line

from network.application.ports import NetworkRepository
from network.domain.model import LineNotFoundError, LineSummary, NearbyStop

MAX_NEARBY_STOPS = 20


class ListLines:
    def __init__(self, repository: NetworkRepository) -> None:
        self._repository = repository

    async def __call__(self) -> Sequence[LineSummary]:
        return await self._repository.list_lines()


class GetLine:
    def __init__(self, repository: NetworkRepository) -> None:
        self._repository = repository

    async def __call__(self, line_id: str) -> Line:
        line = await self._repository.find_line(line_id)
        if line is None:
            raise LineNotFoundError(line_id)
        return line


class FindNearbyStops:
    def __init__(self, repository: NetworkRepository) -> None:
        self._repository = repository

    async def __call__(
        self, latitude: float, longitude: float, radius_meters: int
    ) -> Sequence[NearbyStop]:
        return await self._repository.nearby_stops(
            latitude, longitude, radius_meters, MAX_NEARBY_STOPS
        )
