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

    def visible_arrivals(self, vehicle_id: str, now: datetime) -> VehicleArrivals | None:
        """Arrivals are shown only for a visible vehicle still on the same trip.

        Both streams are replayed independently, so arrivals may be known before the position.
        """
        vehicle = self._positions.get(vehicle_id, now)
        arrivals = self._arrivals.get(vehicle_id, now)
        if vehicle is None or arrivals is None or arrivals.trip_id != vehicle.trip_id:
            return None
        return arrivals

    def snapshot(self, now: datetime) -> Snapshot:
        vehicles = self._positions.current(now)
        visible = (self.visible_arrivals(vehicle.vehicle_id, now) for vehicle in vehicles)
        return Snapshot(now, vehicles, tuple(item for item in visible if item is not None))
