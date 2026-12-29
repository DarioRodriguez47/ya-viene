from typing import Protocol

from live.domain.values import Snapshot, VehicleArrivals, VehiclePosition


class MessageEncoder(Protocol):
    """Turns what changed into the text sent to clients."""

    def snapshot(self, snapshot: Snapshot) -> str: ...

    def vehicle(self, position: VehiclePosition) -> str: ...

    def arrivals(self, arrivals: VehicleArrivals) -> str: ...

    def vehicle_gone(self, vehicle_id: str) -> str: ...
