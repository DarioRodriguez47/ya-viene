import httpx
import pytest
from fastapi import FastAPI
from yaviene_platform.http import Problem, install_health, install_problem_handlers


@pytest.fixture
def client() -> httpx.AsyncClient:
    app = FastAPI()
    install_problem_handlers(app)
    install_health(app)

    @app.get("/lines/{number}")
    async def line(number: int) -> None:
        raise Problem(404, "Unknown line", f"line {number} does not exist")

    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.mark.parametrize(
    ("path", "status", "title"),
    [
        ("/lines/9", 404, "Unknown line"),
        ("/lines/nine", 422, "Invalid request"),
        ("/nowhere", 404, "Not Found"),
    ],
)
async def test_errors_are_problem_details(
    client: httpx.AsyncClient, path: str, status: int, title: str
) -> None:
    response = await client.get(path)

    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() | {"detail": ""} == {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": "",
    }


async def test_health(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")

    assert (response.status_code, response.json()) == (200, {"status": "ok"})
