"""Publishes how far behind each consumer group is, measured where the pipeline is watched."""

import logging
from collections.abc import Iterable

from opentelemetry.metrics import Meter
from redis.exceptions import RedisError
from yaviene_platform.clock import Clock

from live.application.ports import PipelineProbe

LAG_GAUGE = "consumer.lag"
MEASURE_SECONDS = 5.0

_logger = logging.getLogger(__name__)


class ConsumerLagGauge:
    def __init__(
        self, probe: PipelineProbe, consumers: Iterable[tuple[str, str]], meter: Meter
    ) -> None:
        self._probe = probe
        self._consumers = tuple(consumers)
        self._gauge = meter.create_gauge(LAG_GAUGE, unit="{event}")

    async def measure(self) -> None:
        """Events a group has not finished: the ones unread plus the ones unacknowledged."""
        for group, channel in self._consumers:
            progress = await self._probe.consumer_progress(group, channel)
            self._gauge.set(progress.lag + progress.pending, {"group": group})

    async def run(self, clock: Clock) -> None:
        while True:
            try:
                await self.measure()
            except RedisError:
                _logger.warning("cannot measure the consumer lag", exc_info=True)
            await clock.sleep(MEASURE_SECONDS)
