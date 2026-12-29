from datetime import datetime

from live.domain.freshest import FreshestByVehicle
from live.domain.values import Snapshot, VehicleArrivals, VehiclePosition


class LineView:
    """What a passenger of one line should see right now."""

    def __init__(self) -> None:
        self._positions = FreshestByVehicle[VehiclePosition]()
        self._arrivals = FreshestByVehicle[VehicleArrivals]()

    def move(self, position: VehiclePosition, now: datetime) -> bool:
        """True when clients need to hear about it."""
        return self._positions.keep(position, now)

    def predict(self, arrivals: VehicleArrivals, now: datetime) -> bool:
        return self._arrivals.keep(arrivals, now)

    def expire(self, now: datetime) -> tuple[str, ...]:
        """Vehicles that have been silent too long, each reported once."""
        self._arrivals.drop_expired(now)
        return self._positions.drop_expired(now)

    def snapshot(self, now: datetime) -> Snapshot:
        """Arrivals are included only for a visible vehicle still on the same trip.

        Both streams are replayed independently, so arrivals may be known before the position.
        """
        vehicles = self._positions.current(now)
        trips = {(vehicle.vehicle_id, vehicle.trip_id) for vehicle in vehicles}
        arrivals = tuple(
            item for item in self._arrivals.current(now) if (item.vehicle_id, item.trip_id) in trips
        )
        return Snapshot(now, vehicles, arrivals)
