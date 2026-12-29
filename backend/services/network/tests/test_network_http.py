"""The HTTP behaviour that needs no database."""

from collections.abc import AsyncIterator, Sequence

import pytest
from httpx import ASGITransport, AsyncClient
from network.application.queries import MAX_NEARBY_STOPS
from network.domain.model import LineSummary, NearbyStop
from network.entrypoints.http import create_app
from yaviene_platform.contracts import Direction
from yaviene_platform.network import Line, LineDirection, Stop

STOP = Stop("x:northbound:a", "A", -0.22, -78.51, 0.0)
LINE = Line(
    id="x",
    code="X",
    name="Line X",
    system="trolebus",
    south_terminal="A",
    north_terminal="B",
    directions=(LineDirection(Direction.NORTHBOUND, 1.0, ((-78.51, -0.22),), (STOP,)),),
)


class InMemoryRepository:
    def __init__(self) -> None:
        self.searches: list[tuple[float, float, int, int]] = []

    async def list_lines(self) -> Sequence[LineSummary]:
        return [LineSummary("x", "X", "Line X", "trolebus", "A", "B")]

    async def find_line(self, line_id: str) -> Line | None:
        return {LINE.id: LINE}.get(line_id)

    async def nearby_stops(
        self, latitude: float, longitude: float, radius_meters: int, limit: int
    ) -> Sequence[NearbyStop]:
        self.searches.append((latitude, longitude, radius_meters, limit))
        return [NearbyStop(STOP, "x", Direction.NORTHBOUND, 12.5)]


@pytest.fixture
def repository() -> InMemoryRepository:
    return InMemoryRepository()


@pytest.fixture
async def client(repository: InMemoryRepository) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=create_app(repository))
    async with AsyncClient(transport=transport, base_url="http://network") as client:
        yield client


async def test_the_wire_format_is_camel_case(client: AsyncClient) -> None:
    line = (await client.get("/v1/lines/x")).json()

    assert line["southTerminal"] == "A"
    assert line["directions"][0]["lengthMeters"] == 1.0
    assert line["directions"][0]["stops"][0]["progressMeters"] == 0.0


async def test_an_unknown_line_is_a_problem(client: AsyncClient) -> None:
    response = await client.get("/v1/lines/nope")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["detail"] == "there is no line 'nope'"


@pytest.mark.parametrize("path", ["/v1/lines", "/v1/lines/x"])
@pytest.mark.parametrize("validator", ["{}", "W/{}", '"other", {}'])
async def test_a_known_validator_gets_not_modified(
    client: AsyncClient, path: str, validator: str
) -> None:
    first = await client.get(path)
    etag = first.headers["etag"]

    second = await client.get(path, headers={"If-None-Match": validator.format(etag)})

    assert first.headers["cache-control"] == "public, max-age=300"
    assert second.status_code == 304
    assert second.headers["etag"] == etag
    assert not second.content


async def test_a_stale_validator_gets_the_body(client: AsyncClient) -> None:
    response = await client.get("/v1/lines", headers={"If-None-Match": '"stale"'})

    assert response.status_code == 200


async def test_nearby_defaults_to_a_kilometre_and_caps_the_results(
    client: AsyncClient, repository: InMemoryRepository
) -> None:
    await client.get("/v1/stops/nearby", params={"latitude": -0.2, "longitude": -78.5})

    assert repository.searches == [(-0.2, -78.5, 1000, MAX_NEARBY_STOPS)]


@pytest.mark.parametrize(
    "params",
    [
        {"longitude": -78.5},
        {"latitude": 91, "longitude": -78.5},
        {"latitude": "nan", "longitude": -78.5},
        {"latitude": -0.2, "longitude": 181},
        {"latitude": -0.2, "longitude": -78.5, "radiusMeters": 49},
        {"latitude": -0.2, "longitude": -78.5, "radiusMeters": 3001},
    ],
)
async def test_invalid_coordinates_are_a_problem(
    client: AsyncClient, params: dict[str, str | float]
) -> None:
    response = await client.get("/v1/stops/nearby", params=params)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"


async def test_health(client: AsyncClient) -> None:
    assert (await client.get("/health")).status_code == 200
