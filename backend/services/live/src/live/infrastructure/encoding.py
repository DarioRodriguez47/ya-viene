"""The messages of contracts/websocket/live-message.schema.json.

Payloads were validated when their event was read and are already the JSON the contract sends,
so messages are put together around them: rebuilding them took a quarter of the work.
"""

import json
from collections.abc import Iterable

from live.domain.values import Snapshot, VehicleArrivals, VehiclePosition


class JsonMessageEncoder:
    def snapshot(self, snapshot: Snapshot) -> str:
        sent_at = json.dumps(snapshot.sent_at.isoformat())
        vehicles = _array(vehicle.payload for vehicle in snapshot.vehicles)
        arrivals = _array(item.payload for item in snapshot.arrivals)
        return (
            f'{{"type":"snapshot","sentAt":{sent_at},"vehicles":{vehicles},"arrivals":{arrivals}}}'
        )

    def vehicle(self, position: VehiclePosition) -> str:
        return f'{{"type":"vehicle","vehicle":{position.payload}}}'

    def arrivals(self, arrivals: VehicleArrivals) -> str:
        return f'{{"type":"arrivals","arrivals":{arrivals.payload}}}'

    def vehicle_gone(self, vehicle_id: str) -> str:
        return f'{{"type":"vehicle-gone","vehicleId":{json.dumps(vehicle_id)}}}'


def _array(payloads: Iterable[str]) -> str:
    return f"[{','.join(payloads)}]"
