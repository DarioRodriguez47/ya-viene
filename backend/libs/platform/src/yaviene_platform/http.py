"""Errors as application/problem+json (RFC 9457) and the health endpoint."""

from collections.abc import MutableMapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.telemetry import TelemetryConfig
from starlette.exceptions import HTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"
HEALTH_PATH = "/health"


class Problem(Exception):  # noqa: N818 - the name of the RFC 9457 document it becomes
    def __init__(
        self,
        status: int,
        title: str | None = None,
        detail: str | None = None,
        type: str = "about:blank",
    ) -> None:
        self.status = status
        self.title = title or HTTPStatus(status).phrase
        self.detail = detail
        self.type = type
        super().__init__(detail or self.title)


def install_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(Problem, _on_problem)
    app.add_exception_handler(RequestValidationError, _on_invalid_request)
    app.add_exception_handler(HTTPException, _on_http_error)


def _is_probe(scope: MutableMapping[str, Any]) -> bool:
    return bool(scope.get("path") == HEALTH_PATH)


# Probes arrive every few seconds and would bury the traces and request metrics worth reading.
SERVICE_TELEMETRY: TelemetryConfig = {"exclude": _is_probe}


def install_health(app: FastAPI) -> None:
    app.add_api_route(HEALTH_PATH, _health, methods=["GET"], include_in_schema=False)


async def _health() -> dict[str, str]:
    return {"status": "ok"}


def _response(problem: Problem) -> JSONResponse:
    body = {"type": problem.type, "title": problem.title, "status": problem.status}
    if problem.detail:
        body["detail"] = problem.detail
    return JSONResponse(body, status_code=problem.status, media_type=PROBLEM_MEDIA_TYPE)


async def _on_problem(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, Problem)
    return _response(error)


async def _on_invalid_request(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    detail = "; ".join(
        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}" for item in error.errors()
    )
    return _response(Problem(422, "Invalid request", detail))


async def _on_http_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, HTTPException)
    return _response(Problem(error.status_code, detail=str(error.detail)))
