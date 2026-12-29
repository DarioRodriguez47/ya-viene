from collections.abc import Iterable
from dataclasses import dataclass, replace

from arrivals.domain.calibration import Calibration
from arrivals.domain.errors import UnknownRouteError
from arrivals.domain.measurement import Outcome, PendingPredictions, records_of
from arrivals.domain.movement import Movement
from arrivals.domain.prediction import Prediction, Predictor
from arrivals.domain.route import Route
from arrivals.domain.travel_time import SegmentTimes
from arrivals.domain.trip import Crossing, TripState


@dataclass(frozen=True, slots=True)
class Step:
    """What one movement taught the model and what it now predicts."""

    prediction: Prediction
    crossings: tuple[Crossing, ...]
    outcomes: tuple[Outcome, ...]


class ArrivalModel:
    """Learns segment times and range widths from movements and predicts from them."""

    def __init__(self, routes: Iterable[Route]) -> None:
        self._routes = {route.key: route for route in routes}
        self._segments = SegmentTimes()
        self._calibration = Calibration()
        self._predictor = Predictor(self._segments, self._calibration)
        self._pending = PendingPredictions()
        self._trips: dict[str, TripState] = {}

    def apply(self, movement: Movement) -> Step | None:
        """None when the movement was already accounted for."""
        previous = self._trips.get(movement.vehicle_id)
        if previous and previous.is_stale(movement):
            return None
        route = self._route(movement)
        state = self._resume(previous, movement)
        advanced, crossings = state.advance(route, movement)
        self._trips[movement.vehicle_id] = advanced
        for run in state.runs(crossings):
            self._segments.observe(route, run.segment_index, run.seconds)
        outcomes = self._measure(route, movement, crossings)
        # From the furthest point reached: GPS jitter must not bring a passed stop back.
        furthest = replace(movement, progress_meters=advanced.progress_meters)
        prediction = self._predictor.predict(route, furthest)
        self._pending.remember(records_of(route, prediction))
        return Step(prediction, crossings, outcomes)

    def _route(self, movement: Movement) -> Route:
        route = self._routes.get((movement.line_id, movement.direction))
        if route is None:
            raise UnknownRouteError(movement.line_id, movement.direction)
        return route

    def _resume(self, previous: TripState | None, movement: Movement) -> TripState:
        """A new trip starts from scratch and drops what the old one left unmeasured."""
        if previous and previous.trip_id == movement.trip_id:
            return previous
        if previous:
            self._pending.forget(previous.trip_id)
        return TripState.starting(movement)

    def _measure(
        self, route: Route, movement: Movement, crossings: tuple[Crossing, ...]
    ) -> tuple[Outcome, ...]:
        outcomes = tuple(
            outcome
            for crossing in crossings
            for outcome in self._pending.resolve(
                movement.trip_id, route.stops[crossing.stop_index].id, crossing.at
            )
        )
        for outcome in outcomes:
            self._calibration.observe(outcome.horizon, covered=outcome.covered)
        return outcomes
