import hashlib
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Header, Query, Response
from pydantic import TypeAdapter
from yaviene_platform.http import (
    SERVICE_TELEMETRY,
    Problem,
    install_health,
    install_problem_handlers,
)
from yaviene_platform.network import Line

from network.application.ports import NetworkRepository
from network.application.queries import FindNearbyStops, GetLine, ListLines
from network.domain.model import LineNotFoundError
from network.entrypoints.bodies import LineSummaryBody, NearbyStopBody

# The network changes only on redeploy; the ETag makes revalidating after that cheap.
CACHE_CONTROL = "public, max-age=300"

_SUMMARIES = TypeAdapter(list[LineSummaryBody])
_LINE = TypeAdapter(Line)
_NEARBY = TypeAdapter(list[NearbyStopBody])

IfNoneMatch = Annotated[str | None, Header()]


def create_app(repository: NetworkRepository, **options: Any) -> FastAPI:
    app = FastAPI(title="Network", version="1.0.0", telemetry=SERVICE_TELEMETRY, **options)
    install_problem_handlers(app)
    install_health(app)
    app.include_router(_router(repository))
    return app


def _router(repository: NetworkRepository) -> APIRouter:
    list_lines = ListLines(repository)
    get_line = GetLine(repository)
    find_nearby_stops = FindNearbyStops(repository)
    router = APIRouter(prefix="/v1")

    @router.get("/lines")
    async def lines(if_none_match: IfNoneMatch = None) -> Response:
        summaries = _SUMMARIES.validate_python(await list_lines(), from_attributes=True)
        return _cacheable(_SUMMARIES.dump_json(summaries, by_alias=True), if_none_match)

    @router.get("/lines/{line_id}")
    async def line(line_id: str, if_none_match: IfNoneMatch = None) -> Response:
        try:
            found = await get_line(line_id)
        except LineNotFoundError as error:
            raise Problem(404, detail=str(error)) from error
        return _cacheable(_LINE.dump_json(found, by_alias=True), if_none_match)

    @router.get("/stops/nearby")
    async def nearby(
        latitude: Annotated[float, Query(ge=-90, le=90)],
        longitude: Annotated[float, Query(ge=-180, le=180)],
        radius_meters: Annotated[int, Query(alias="radiusMeters", ge=50, le=3000)] = 1000,
    ) -> Response:
        stops = await find_nearby_stops(latitude, longitude, radius_meters)
        bodies = _NEARBY.validate_python(stops, from_attributes=True)
        return _json(_NEARBY.dump_json(bodies, by_alias=True))

    return router


def _json(body: bytes, headers: dict[str, str] | None = None) -> Response:
    return Response(body, media_type="application/json", headers=headers)


def _cacheable(body: bytes, if_none_match: str | None) -> Response:
    etag = f'"{hashlib.sha256(body).hexdigest()[:32]}"'
    headers = {"ETag": etag, "Cache-Control": CACHE_CONTROL}
    # Proxies may weaken the validator, and If-None-Match compares weakly anyway.
    known = {tag.strip().removeprefix("W/") for tag in (if_none_match or "").split(",")}
    if etag in known:
        return Response(status_code=304, headers=headers)
    return _json(body, headers)
