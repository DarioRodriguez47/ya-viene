import logging
from collections.abc import Sequence
from http import HTTPStatus

import httpx
from yaviene_platform.contracts import PositionReported

from simulator.application.ports import BatchRejectedError, DeliveryError, DeviceKeyRejectedError
from simulator.domain.values import PositionReport

POSITIONS_PATH = "v1/positions"
_BAD_BATCH = frozenset({HTTPStatus.REQUEST_ENTITY_TOO_LARGE, HTTPStatus.UNPROCESSABLE_ENTITY})

_logger = logging.getLogger(__name__)


class IngestionClient:
    """Posts batches as contracts/openapi/ingestion.yaml describes them."""

    def __init__(self, client: httpx.AsyncClient, device_key: str) -> None:
        self._client = client
        self._headers = {"X-Device-Key": device_key}

    async def send(self, reports: Sequence[PositionReport]) -> None:
        body = {"positions": [_wire(report) for report in reports]}
        try:
            response = await self._client.post(POSITIONS_PATH, json=body, headers=self._headers)
        except httpx.HTTPError as error:
            raise DeliveryError(f"ingestion unreachable: {error!r}") from error
        _check(response)
        _log_rejected(response)


def _check(response: httpx.Response) -> None:
    status = response.status_code
    if status == HTTPStatus.ACCEPTED:
        return
    if status == HTTPStatus.UNAUTHORIZED:
        raise DeviceKeyRejectedError(
            "ingestion rejected the device key (401): check that DEVICE_KEY matches its own"
        )
    if status in _BAD_BATCH:
        raise BatchRejectedError(f"ingestion answered {status}: {response.text}")
    raise DeliveryError(f"ingestion answered {status}", _retry_after_seconds(response))


def _retry_after_seconds(response: httpx.Response) -> float:
    value = response.headers.get("Retry-After", "")
    return float(value) if value.isdecimal() else 0.0


def _log_rejected(response: httpx.Response) -> None:
    rejected = response.json()["rejected"]
    if rejected:
        _logger.warning("ingestion rejected %d positions, first: %s", len(rejected), rejected[0])


def _wire(report: PositionReport) -> dict[str, object]:
    return PositionReported(
        vehicle_id=report.vehicle_id,
        trip_id=report.trip_id,
        line_id=report.line_id,
        direction=report.direction,
        recorded_at=report.recorded_at,
        latitude=report.point.latitude,
        longitude=report.point.longitude,
        speed_kmh=report.speed_kmh,
    ).model_dump(mode="json")
