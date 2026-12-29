"""Applies the events of the streams to the hub."""

import logging
from collections.abc import Callable

from opentelemetry import trace
from pydantic import ValidationError
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Channel,
    Event,
    VehicleData,
    VehicleMoved,
    event_from_json,
)
from yaviene_platform.telemetry import extract_context

from live.application.hub import LiveHub
from live.domain.values import Arrival, Direction, VehicleArrivals, VehiclePosition

_logger = logging.getLogger(__name__)
_tracer = trace.get_tracer(__name__)


class EventHandler:
    def __init__(self, hub: LiveHub) -> None:
        self._hub = hub
        self._appliers: dict[Channel, Callable[[Event[VehicleData]], None]] = {
            Channel.VEHICLES_MOVED: self._move,
            Channel.ARRIVALS_PREDICTED: self._predict,
        }

    def handle(self, channel: Channel, raw: str | None) -> None:
        """Skips what does not follow the contract: reading it again would not improve it."""
        try:
            event = event_from_json(channel, raw or "")
        except ValidationError as error:
            _logger.warning("skipping a malformed event of %s: %s", channel, error)
            return
        with _tracer.start_as_current_span(
            f"show {channel}", context=extract_context(event), kind=trace.SpanKind.CONSUMER
        ):
            self._appliers[channel](event)

    def _move(self, event: Event[VehicleData]) -> None:
        assert isinstance(event.data, VehicleMoved)
        self._hub.move(_position(event.data))

    def _predict(self, event: Event[VehicleData]) -> None:
        assert isinstance(event.data, ArrivalsPredicted)
        self._hub.predict(_arrivals(event.data))


def _position(data: VehicleMoved) -> VehiclePosition:
    return VehiclePosition(
        data.vehicle_id,
        data.trip_id,
        data.line_id,
        Direction(data.direction),
        data.recorded_at,
        data.latitude,
        data.longitude,
        data.speed_kmh,
        data.progress_meters,
        data.off_route_meters,
    )


def _arrivals(data: ArrivalsPredicted) -> VehicleArrivals:
    return VehicleArrivals(
        data.vehicle_id,
        data.trip_id,
        data.line_id,
        Direction(data.direction),
        data.based_on,
        tuple(
            Arrival(item.stop_id, item.earliest_at, item.expected_at, item.latest_at)
            for item in data.arrivals
        ),
    )
