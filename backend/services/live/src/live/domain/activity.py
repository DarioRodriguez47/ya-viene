from datetime import datetime

from live.domain.freshest import FreshestByVehicle
from live.domain.values import VehiclePosition


class Activity:
    """How much the whole fleet is moving, whatever the line."""

    def __init__(self) -> None:
        self._positions = FreshestByVehicle[VehiclePosition]()
        self._last_movement_at: datetime | None = None

    @property
    def last_movement_at(self) -> datetime | None:
        return self._last_movement_at

    def record(self, position: VehiclePosition, now: datetime) -> None:
        # A movement too old to count as active still tells when the fleet last moved.
        latest = self._last_movement_at or position.recorded_at
        self._last_movement_at = max(latest, position.recorded_at)
        self._positions.keep(position, now)

    def active_vehicles(self, now: datetime) -> int:
        self._positions.drop_expired(now)
        return len(self._positions.current(now))
