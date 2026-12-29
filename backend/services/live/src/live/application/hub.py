"""Fans the state of each line out to its clients.

Nothing here awaits between changing a view and queueing the message, so a new client gets every
change after its snapshot exactly once.
"""

from collections.abc import Callable, Iterable
from datetime import datetime

from yaviene_platform.clock import Clock

from live.application.ports import MessageEncoder
from live.application.subscription import QUEUE_SIZE, Subscription
from live.domain.activity import Activity
from live.domain.line_view import LineView
from live.domain.values import VehicleArrivals, VehiclePosition

EXPIRY_INTERVAL_SECONDS = 1.0


class UnknownLineError(Exception):
    def __init__(self, line_id: str) -> None:
        super().__init__(f"there is no line {line_id!r}")


class _Line:
    def __init__(self) -> None:
        self.view = LineView()
        self.subscriptions: set[Subscription] = set()

    def publish(self, encode: Callable[[], str]) -> None:
        if not self.subscriptions:
            return
        message = encode()
        too_slow = [client for client in self.subscriptions if not client.offer(message)]
        self.subscriptions.difference_update(too_slow)


class LiveHub:
    def __init__(
        self,
        encoder: MessageEncoder,
        activity: Activity,
        clock: Clock,
        queue_size: int = QUEUE_SIZE,
    ) -> None:
        self._encoder = encoder
        self._activity = activity
        self._clock = clock
        self._queue_size = queue_size
        self._lines: dict[str, _Line] = {}

    def open_lines(self, line_ids: Iterable[str]) -> None:
        for line_id in line_ids:
            self._lines.setdefault(line_id, _Line())

    def subscribe(self, line_id: str) -> Subscription:
        line = self._lines.get(line_id)
        if line is None:
            raise UnknownLineError(line_id)
        subscription = Subscription(line_id, self._queue_size)
        subscription.offer(self._encoder.snapshot(line.view.snapshot(self._clock.now())))
        line.subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._lines[subscription.line_id].subscriptions.discard(subscription)

    def subscriber_count(self, line_id: str) -> int:
        return len(self._lines[line_id].subscriptions)

    def move(self, position: VehiclePosition) -> None:
        now = self._clock.now()
        self._activity.record(position, now)
        line = self._lines.get(position.line_id)
        if line is None:
            return
        hidden = line.view.visible_arrivals(position.vehicle_id, now) is None
        if not line.view.move(position, now):
            return
        line.publish(lambda: self._encoder.vehicle(position))
        # Arrivals known before the position become visible with it.
        if hidden:
            self._publish_arrivals(line, position.vehicle_id, now)

    def predict(self, arrivals: VehicleArrivals) -> None:
        now = self._clock.now()
        line = self._lines.get(arrivals.line_id)
        if line is None or not line.view.predict(arrivals, now):
            return
        self._publish_arrivals(line, arrivals.vehicle_id, now)

    def expire(self) -> None:
        now = self._clock.now()
        for line in self._lines.values():
            for vehicle_id in line.view.expire(now):
                self._publish_gone(line, vehicle_id)

    async def expire_forever(self) -> None:
        while True:
            await self._clock.sleep(EXPIRY_INTERVAL_SECONDS)
            self.expire()

    def _publish_arrivals(self, line: _Line, vehicle_id: str, now: datetime) -> None:
        visible = line.view.visible_arrivals(vehicle_id, now)
        if visible is not None:
            line.publish(lambda: self._encoder.arrivals(visible))

    def _publish_gone(self, line: _Line, vehicle_id: str) -> None:
        line.publish(lambda: self._encoder.vehicle_gone(vehicle_id))
