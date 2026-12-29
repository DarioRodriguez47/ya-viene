from collections.abc import Iterable
from dataclasses import dataclass, replace

from arrivals.domain.calibration import Calibration
from arrivals.domain.errors import UnknownRouteError
from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import Outcome, PendingPredictions, PredictionRecord, records_of
from arrivals.domain.movement import Movement
from arrivals.domain.prediction import Prediction, Predictor
from arrivals.domain.route import Route
from arrivals.domain.state import ModelState, Observation, SegmentKey
from arrivals.domain.travel_time import SegmentTimes, TravelTime
from arrivals.domain.trip import Crossing, SegmentRun, TripState


@dataclass(frozen=True, slots=True)
class Step:
    """What one movement taught the model and what it now predicts."""

    vehicle_id: str
    # Only when it is time to publish one: predicting is most of the work of a movement.
    prediction: Prediction | None
    crossings: tuple[Crossing, ...]
    outcomes: tuple[Outcome, ...]
    # The rest is what changed, so that it can be saved.
    state: TripState
    segments: dict[SegmentKey, TravelTime]
    factors: dict[Horizon, float]
    records: tuple[PredictionRecord, ...]
    observations: tuple[Observation, ...]


class ArrivalModel:
    """Learns segment times and range widths from movements and predicts from them."""

    def __init__(self, routes: Iterable[Route], saved: ModelState | None = None) -> None:
        saved = saved or ModelState()
        self._routes = {route.key: route for route in routes}
        self._segments = SegmentTimes(saved.segments)
        self._calibration = Calibration(saved.factors)
        self._predictor = Predictor(self._segments, self._calibration)
        self._pending = PendingPredictions()
        self._pending.remember(saved.pending)
        self._trips = dict(saved.trips)

    def apply(self, movement: Movement) -> Step | None:
        """None when the movement was already accounted for."""
        previous = self._trips.get(movement.vehicle_id)
        if previous and previous.is_stale(movement):
            return None
        route = self._route(movement)
        state = self._resume(previous, movement)
        advanced, crossings = state.advance(route, movement)
        publish = advanced.is_publication_due(crossed=bool(crossings))
        if publish:
            advanced = advanced.published()
        self._trips[movement.vehicle_id] = advanced
        segments = self._learn(route, state.runs(crossings))
        observations = tuple(
            Observation(movement.trip_id, route.stops[crossing.stop_index].id, crossing.at)
            for crossing in crossings
        )
        outcomes = self._measure(observations)
        prediction = self._predict(route, movement, advanced) if publish else None
        # Only what gets published is worth measuring.
        records = self._pending.remember(records_of(route, prediction)) if prediction else ()
        return Step(
            movement.vehicle_id,
            prediction,
            crossings,
            outcomes,
            advanced,
            segments,
            {outcome.horizon: self._calibration.factor(outcome.horizon) for outcome in outcomes},
            records,
            observations,
        )

    def _predict(self, route: Route, movement: Movement, state: TripState) -> Prediction:
        # From the furthest point reached: GPS jitter must not bring a passed stop back.
        return self._predictor.predict(
            route, replace(movement, progress_meters=state.progress_meters)
        )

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

    def _learn(self, route: Route, runs: tuple[SegmentRun, ...]) -> dict[SegmentKey, TravelTime]:
        return {
            (route.key, run.segment_index): self._segments.observe(
                route, run.segment_index, run.seconds
            )
            for run in runs
        }

    def _measure(self, observations: tuple[Observation, ...]) -> tuple[Outcome, ...]:
        outcomes = tuple(
            outcome
            for seen in observations
            for outcome in self._pending.resolve(seen.trip_id, seen.stop_id, seen.at)
        )
        for outcome in outcomes:
            self._calibration.observe(outcome.horizon, covered=outcome.covered)
        return outcomes
