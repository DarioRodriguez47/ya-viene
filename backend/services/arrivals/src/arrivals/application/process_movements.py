import logging
from collections.abc import Sequence
from datetime import timedelta

from yaviene_platform import contracts
from yaviene_platform.clock import Clock
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Channel,
    Event,
    StopArrival,
    VehicleMoved,
    arrivals_predicted_event,
)

from arrivals.application.ports import ArrivalsStore, Changes, Publisher
from arrivals.domain.errors import UnknownRouteError
from arrivals.domain.model import ArrivalModel, Step
from arrivals.domain.movement import Direction, Movement
from arrivals.domain.prediction import Prediction

RETENTION = timedelta(hours=24)

_logger = logging.getLogger(__name__)


class ProcessMovements:
    """Publishes what a batch predicts, then saves what it taught the model (ADR 3 and 5).

    The model changes before anything is stored, so a failure here leaves memory ahead of
    the database: the caller must not use this instance again.
    """

    def __init__(
        self, model: ArrivalModel, store: ArrivalsStore, publisher: Publisher, clock: Clock
    ) -> None:
        self._model = model
        self._store = store
        self._publisher = publisher
        self._clock = clock

    async def __call__(self, events: Sequence[Event[VehicleMoved]]) -> None:
        changes = Changes()
        predicted: list[Event[ArrivalsPredicted]] = []
        for event in events:
            step = self._apply(event.data)
            if step is None:
                continue
            changes.add(step)
            if step.prediction:
                predicted.append(_predicted_event(step.prediction, event.traceparent))
        if not changes.trips:
            return
        await self._publisher.publish(Channel.ARRIVALS_PREDICTED, predicted)
        await self._store.save(changes, expire_before=self._clock.now() - RETENTION)

    def _apply(self, data: VehicleMoved) -> Step | None:
        try:
            return self._model.apply(_movement(data))
        except UnknownRouteError as error:
            # Retrying cannot help, and the other vehicles must not wait for it.
            _logger.warning("ignoring %s: %s", data.vehicle_id, error)
            return None


def _movement(data: VehicleMoved) -> Movement:
    return Movement(
        data.vehicle_id,
        data.trip_id,
        data.line_id,
        Direction(data.direction.value),
        data.recorded_at,
        data.progress_meters,
    )


def _predicted_event(prediction: Prediction, traceparent: str | None) -> Event[ArrivalsPredicted]:
    movement = prediction.movement
    data = ArrivalsPredicted(
        vehicle_id=movement.vehicle_id,
        trip_id=movement.trip_id,
        line_id=movement.line_id,
        direction=contracts.Direction(movement.direction.value),
        based_on=movement.recorded_at,
        arrivals=tuple(
            StopArrival(
                stop_id=arrival.stop_id,
                earliest_at=arrival.earliest_at,
                expected_at=arrival.expected_at,
                latest_at=arrival.latest_at,
            )
            for arrival in prediction.arrivals
        ),
    )
    return arrivals_predicted_event(data).model_copy(update={"traceparent": traceparent})
