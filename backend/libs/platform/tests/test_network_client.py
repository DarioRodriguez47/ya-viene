from pathlib import Path
from typing import Any

import httpx
import jsonschema
import yaml
from yaviene_platform.contracts import Direction
from yaviene_platform.network_client import NetworkClient
from yaviene_platform.testing import FakeClock

OPENAPI = Path(__file__).parents[4] / "contracts" / "openapi" / "network.yaml"

STOP = {"id": "s1", "name": "Villaflora", "latitude": -0.2, "longitude": -78.5, "progressMeters": 0}
LINE: dict[str, Any] = {
    "id": "trole-c1",
    "code": "C1",
    "name": "Trolebus C1",
    "system": "trolebus",
    "southTerminal": "El Recreo",
    "northTerminal": "La Y",
    "directions": [
        {"direction": way, "lengthMeters": 10.5, "path": [[-78.5, -0.2]], "stops": [STOP]}
        for way in ("northbound", "southbound")
    ],
}


def test_fixture_follows_the_openapi() -> None:
    document = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))
    schema = {"$ref": "#/components/schemas/Line", "components": document["components"]}

    jsonschema.validate(LINE, schema)


async def test_waits_for_the_service_then_loads_every_line() -> None:
    failures: list[Exception | httpx.Response] = [httpx.ConnectError("no"), httpx.Response(503)]

    def answer(request: httpx.Request) -> httpx.Response:
        failure = failures.pop(0) if failures else None
        if isinstance(failure, Exception):
            raise failure
        body = [{"id": LINE["id"]}] if request.url.path == "/v1/lines" else LINE
        return failure or httpx.Response(200, json=body)

    clock = FakeClock()
    client = NetworkClient("http://network", clock=clock, transport=httpx.MockTransport(answer))

    (line,) = await client.load()

    assert clock.sleeps == [1.0, 1.0]
    assert (line.id, line.south_terminal) == ("trole-c1", "El Recreo")
    assert line.directions[1].direction is Direction.SOUTHBOUND
    assert line.directions[0].path == ((-78.5, -0.2),)
    assert line.directions[0].stops[0].progress_meters == 0
