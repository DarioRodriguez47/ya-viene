"""The operations of contracts/openapi/live.yaml."""

from datetime import datetime

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from redis.exceptions import RedisError
from yaviene_platform.http import PROBLEM_MEDIA_TYPE, Problem

from live.application.operations import (
    FaultsDisabledError,
    FaultTooSoonError,
    GetPipeline,
    RequestFault,
)
from live.domain.pipeline import PipelineStatus


class _Body(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, from_attributes=True)


class _ConsumerBody(_Body):
    group: str
    lag: int
    pending: int


class _PartitionBody(_Body):
    partition: int
    owner: str | None


class _PipelineBody(_Body):
    status: PipelineStatus
    active_vehicles: int
    last_movement_at: datetime | None
    consumers: list[_ConsumerBody]
    partitions: list[_PartitionBody]


def operations_router(get_pipeline: GetPipeline, request_fault: RequestFault) -> APIRouter:
    router = APIRouter(prefix="/v1/operations")

    @router.get("/pipeline")
    async def pipeline() -> Response:
        body = _PipelineBody.model_validate(await get_pipeline())
        return Response(body.model_dump_json(by_alias=True), media_type="application/json")

    @router.post("/faults", status_code=202)
    async def faults() -> Response:
        try:
            await request_fault()
        except FaultsDisabledError as error:
            raise Problem(403, detail=str(error)) from error
        return Response(status_code=202)

    return router


def install_operation_errors(app: FastAPI) -> None:
    app.add_exception_handler(FaultTooSoonError, _on_too_soon)
    app.add_exception_handler(RedisError, _on_redis_down)


async def _on_too_soon(_: Request, error: Exception) -> Response:
    assert isinstance(error, FaultTooSoonError)
    headers = {"Retry-After": str(error.retry_after)}
    return _problem(429, "Too Many Requests", str(error), headers)


async def _on_redis_down(_: Request, __: Exception) -> Response:
    return _problem(503, "Service Unavailable", "the event bus is unreachable")


def _problem(
    status: int, title: str, detail: str, headers: dict[str, str] | None = None
) -> Response:
    """The platform's Problem cannot carry headers, and Redis errors are not Problems."""
    body = {"type": "about:blank", "title": title, "status": status, "detail": detail}
    return JSONResponse(body, status, headers, media_type=PROBLEM_MEDIA_TYPE)
