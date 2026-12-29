import hmac
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Header, Request, Response
from fastapi.responses import JSONResponse
from opentelemetry import metrics, trace
from pydantic import ValidationError
from yaviene_platform.http import (
    PROBLEM_MEDIA_TYPE,
    SERVICE_TELEMETRY,
    Problem,
    install_health,
    install_problem_handlers,
)

from ingestion.application.report_positions import ReportPositions
from ingestion.domain.errors import BacklogSaturatedError, QueueUnavailableError
from ingestion.entrypoints.bodies import BatchBody, ReceiptBody, describe, split_batch
from ingestion.entrypoints.metrics import PositionCounter

RETRY_AFTER_SECONDS = 2

_tracer = trace.get_tracer(__name__)

DeviceKey = Annotated[str | None, Header(alias="X-Device-Key")]


def create_app(report: ReportPositions, device_key: str, **options: Any) -> FastAPI:
    app = FastAPI(title="Ingestion", version="1.0.0", telemetry=SERVICE_TELEMETRY, **options)
    install_problem_handlers(app)
    install_health(app)
    app.add_exception_handler(BacklogSaturatedError, _retry_later)
    app.add_exception_handler(QueueUnavailableError, _retry_later)
    counter = PositionCounter(metrics.get_meter("ingestion"))
    app.include_router(_router(report, device_key.encode(), counter))
    return app


def _router(report: ReportPositions, device_key: bytes, counter: PositionCounter) -> APIRouter:
    router = APIRouter(prefix="/v1")

    @router.post("/positions", status_code=202)
    async def positions(request: Request, x_device_key: DeviceKey = None) -> Response:
        with _tracer.start_as_current_span("POST /v1/positions", kind=trace.SpanKind.SERVER):
            # The body is read only after the key, so strangers cost nothing to turn away.
            _authenticate(x_device_key, device_key)
            batch = _parse(await request.body())
            accepted, rejected = split_batch(batch.positions)
            await report(accepted)
            counter.add(accepted=len(accepted), rejected=len(rejected))
        receipt = ReceiptBody(accepted=len(accepted), rejected=rejected)
        return Response(receipt.model_dump_json(), status_code=202, media_type="application/json")

    return router


def _authenticate(given: str | None, expected: bytes) -> None:
    # Starlette decodes headers as latin-1, so this recovers the bytes that were sent.
    if not hmac.compare_digest((given or "").encode("latin-1"), expected):
        raise Problem(401, detail="missing or wrong X-Device-Key")


def _parse(body: bytes) -> BatchBody:
    try:
        return BatchBody.model_validate_json(body)
    except ValidationError as error:
        raise Problem(422, "Invalid request", describe(error)) from error


async def _retry_later(_: Request, error: Exception) -> Response:
    # Problem cannot carry headers, and the platform handler would drop them.
    return JSONResponse(
        {
            "type": "about:blank",
            "title": "Service Unavailable",
            "status": 503,
            "detail": str(error),
        },
        status_code=503,
        headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
        media_type=PROBLEM_MEDIA_TYPE,
    )
