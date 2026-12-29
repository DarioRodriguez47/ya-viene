from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

STOPPED_AFTER = timedelta(seconds=10)
DELAYED_ABOVE_LAG = 200


class PipelineStatus(StrEnum):
    FLOWING = "flowing"
    DELAYED = "delayed"
    STOPPED = "stopped"


@dataclass(frozen=True, slots=True)
class ConsumerProgress:
    group: str
    lag: int
    pending: int


@dataclass(frozen=True, slots=True)
class PartitionOwner:
    partition: int
    owner: str | None


@dataclass(frozen=True, slots=True)
class PipelineHealth:
    status: PipelineStatus
    active_vehicles: int
    last_movement_at: datetime | None
    consumers: tuple[ConsumerProgress, ...]
    partitions: tuple[PartitionOwner, ...]


def pipeline_status(
    last_movement_at: datetime | None, now: datetime, consumers: Sequence[ConsumerProgress]
) -> PipelineStatus:
    if last_movement_at is None or now - last_movement_at >= STOPPED_AFTER:
        return PipelineStatus.STOPPED
    if any(consumer.lag > DELAYED_ABOVE_LAG for consumer in consumers):
        return PipelineStatus.DELAYED
    return PipelineStatus.FLOWING
