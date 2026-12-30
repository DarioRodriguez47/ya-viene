"""Applies the events of the streams to the hub."""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext

from opentelemetry import metrics, trace
from pydantic import ValidationError
from yaviene_platform import telemetry
from yaviene_platform.clock import Clock, SystemClock
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Channel,
    Event,
    VehicleData,
    VehicleMoved,
    event_from_json,
)

from live.application.hub import LiveHub
from live.domain.values import VehicleArrivals, VehiclePosition

_logger = logging.getLogger(__name__)
_tracer = trace.get_tracer(__name__)
_delay = metrics.get_meter(__name__).create_histogram(
    "live.delay",
    unit="s",
    description="From the moment a bus recorded a position until live shows it",
    explicit_bucket_boundaries_advisory=[0.05, 0.1, 0.25, 0.5, 0.75, 1, 2, 5, 10, 30],
)


class EventHandler:
    def __init__(self, hub: LiveHub, clock: Clock | None = None) -> None:
        self._hub = hub
        self._clock = clock or SystemClock()
        # Even a span that records nothing costs, and this runs for every event.
        self._traced = telemetry.enabled()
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
        with self._span(channel, event):
            self._appliers[channel](event)

    def _span(self, channel: Channel, event: Event[VehicleData]) -> AbstractContextManager[object]:
        if not self._traced:
            return nullcontext()
        return _tracer.start_as_current_span(
            f"show {channel}",
            context=telemetry.extract_context(event),
            kind=trace.SpanKind.CONSUMER,
        )

    def _move(self, event: Event[VehicleData]) -> None:
        assert isinstance(event.data, VehicleMoved)
        self._hub.move(_position(event.data))
        _delay.record((self._clock.now() - event.data.recorded_at).total_seconds())

    def _predict(self, event: Event[VehicleData]) -> None:
        assert isinstance(event.data, ArrivalsPredicted)
        self._hub.predict(_arrivals(event.data))


def _position(data: VehicleMoved) -> VehiclePosition:
    return VehiclePosition(
        data.vehicle_id, data.trip_id, data.line_id, data.recorded_at, data.model_dump_json()
    )


def _arrivals(data: ArrivalsPredicted) -> VehicleArrivals:
    return VehicleArrivals(
        data.vehicle_id, data.trip_id, data.line_id, data.based_on, data.model_dump_json()
    )
