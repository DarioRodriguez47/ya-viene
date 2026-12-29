from typing import Protocol

from live.domain.pipeline import ConsumerProgress, PartitionOwner
from live.domain.values import Snapshot, VehicleArrivals, VehiclePosition


class MessageEncoder(Protocol):
    """Turns what changed into the text sent to clients."""

    def snapshot(self, snapshot: Snapshot) -> str: ...

    def vehicle(self, position: VehiclePosition) -> str: ...

    def arrivals(self, arrivals: VehicleArrivals) -> str: ...

    def vehicle_gone(self, vehicle_id: str) -> str: ...


class PipelineProbe(Protocol):
    async def consumer_progress(self, group: str, channel: str) -> ConsumerProgress: ...

    async def partition_owners(self, group: str) -> tuple[PartitionOwner, ...]: ...


class FaultSwitch(Protocol):
    async def claim_cooldown(self, seconds: int) -> int | None:
        """None when claimed, otherwise the seconds left until it can be."""
        ...

    async def request_crash(self, expires_in: int) -> None:
        """Asks one tracking worker to crash; if none takes it in time, it is dropped."""
        ...
