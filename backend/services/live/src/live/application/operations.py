from yaviene_platform.clock import Clock
from yaviene_platform.contracts import Channel

from live.application.ports import FaultSwitch, PipelineProbe
from live.domain.activity import Activity
from live.domain.pipeline import PipelineHealth, pipeline_status

# Each consumer group and the channel it reads.
CONSUMERS = (("tracking", Channel.POSITIONS_REPORTED), ("arrivals", Channel.VEHICLES_MOVED))
# The group whose workers split the partitions and can be crashed on purpose.
WORKER_GROUP = "tracking"
FAULT_COOLDOWN_SECONDS = 30


class FaultsDisabledError(Exception):
    def __init__(self) -> None:
        super().__init__("fault injection is disabled")


class FaultTooSoonError(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__(f"a fault was injected recently, retry in {retry_after} s")
        self.retry_after = retry_after


class GetPipeline:
    def __init__(self, probe: PipelineProbe, activity: Activity, clock: Clock) -> None:
        self._probe = probe
        self._activity = activity
        self._clock = clock

    async def __call__(self) -> PipelineHealth:
        consumers = tuple(
            [await self._probe.consumer_progress(group, channel) for group, channel in CONSUMERS]
        )
        partitions = await self._probe.partition_owners(WORKER_GROUP)
        now = self._clock.now()
        last_movement_at = self._activity.last_movement_at
        return PipelineHealth(
            status=pipeline_status(last_movement_at, now, consumers),
            active_vehicles=self._activity.active_vehicles(now),
            last_movement_at=last_movement_at,
            consumers=consumers,
            partitions=partitions,
        )


class RequestFault:
    def __init__(self, switch: FaultSwitch, *, enabled: bool) -> None:
        self._switch = switch
        self._enabled = enabled

    async def __call__(self) -> None:
        if not self._enabled:
            raise FaultsDisabledError
        retry_after = await self._switch.claim_cooldown(FAULT_COOLDOWN_SECONDS)
        if retry_after is not None:
            raise FaultTooSoonError(retry_after)
        await self._switch.request_crash(FAULT_COOLDOWN_SECONDS)
