import asyncio
import json
from contextlib import suppress
from datetime import timedelta
from typing import Any

import pytest
from live.application.hub import LiveHub, UnknownLineError
from live.application.subscription import Subscription
from live.domain.activity import Activity
from live.entrypoints.events import EventHandler
from live.infrastructure.encoding import JsonMessageEncoder
from yaviene_platform.contracts import Channel
from yaviene_platform.testing import FakeClock

LINE = "trole-c1"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def activity() -> Activity:
    return Activity()


@pytest.fixture
def hub(clock: FakeClock, activity: Activity) -> LiveHub:
    hub = LiveHub(JsonMessageEncoder(), activity, clock)
    hub.open_lines([LINE, "ecovia-e1"])
    return hub


@pytest.fixture
def move(hub: LiveHub, clock: FakeClock, moved: Any) -> Any:
    def apply(**values: Any) -> None:
        event = moved(clock.now(), **values)
        EventHandler(hub).handle(Channel.VEHICLES_MOVED, event.to_json())

    return apply


@pytest.fixture
def predict(hub: LiveHub, clock: FakeClock, predicted: Any) -> Any:
    def apply(**values: Any) -> None:
        event = predicted(clock.now(), **values)
        EventHandler(hub).handle(Channel.ARRIVALS_PREDICTED, event.to_json())

    return apply


async def received(client: Subscription) -> list[dict[str, Any]]:
    """Everything queued for the client."""
    messages: list[dict[str, Any]] = []
    with suppress(TimeoutError):
        while True:
            async with asyncio.timeout(0.001):
                messages.append(json.loads(await client.next_message()))
    return messages


def types(messages: list[dict[str, Any]]) -> list[str]:
    return [message["type"] for message in messages]


async def test_a_snapshot_comes_first_then_only_changes_of_the_line(
    hub: LiveHub, move: Any, clock: FakeClock
) -> None:
    move()
    client = hub.subscribe(LINE)
    clock.advance(1)
    move()
    move(vehicle="BUS-9", line="ecovia-e1")

    messages = await received(client)

    assert types(messages) == ["snapshot", "vehicle"]
    assert [item["vehicleId"] for item in messages[0]["vehicles"]] == ["BUS-1"]
    assert messages[1]["vehicle"]["vehicleId"] == "BUS-1"


async def test_a_repeated_event_is_not_announced(hub: LiveHub, move: Any) -> None:
    move()
    client = hub.subscribe(LINE)
    move()

    assert types(await received(client)) == ["snapshot"]


async def test_arrivals_are_announced_once_their_vehicle_is_visible(
    hub: LiveHub, move: Any, predict: Any, clock: FakeClock
) -> None:
    client = hub.subscribe(LINE)
    predict()
    move()
    clock.advance(1)
    move()
    predict()

    messages = await received(client)

    assert types(messages) == ["snapshot", "vehicle", "arrivals", "vehicle", "arrivals"]


async def test_a_new_trip_brings_the_arrivals_already_known_for_it(
    hub: LiveHub, move: Any, predict: Any, clock: FakeClock
) -> None:
    move(trip=1)
    client = hub.subscribe(LINE)
    clock.advance(1)
    predict(trip=2)
    move(trip=2)

    assert types(await received(client)) == ["snapshot", "vehicle", "arrivals"]


async def test_a_silent_vehicle_is_announced_gone_and_leaves_the_snapshot(
    hub: LiveHub, move: Any, clock: FakeClock
) -> None:
    move()
    client = hub.subscribe(LINE)

    clock.advance(59)
    hub.expire()
    assert types(await received(client)) == ["snapshot"]
    clock.advance(1)
    hub.expire()

    assert await received(client) == [{"type": "vehicle-gone", "vehicleId": "BUS-1"}]
    assert (await received(hub.subscribe(LINE)))[0]["vehicles"] == []


async def test_expiry_runs_on_the_clock(hub: LiveHub, move: Any) -> None:
    move()
    client = hub.subscribe(LINE)
    task = asyncio.create_task(hub.expire_forever())

    async with asyncio.timeout(5):
        await client.next_message()
        gone = json.loads(await client.next_message())
    task.cancel()

    assert gone["type"] == "vehicle-gone"


async def test_a_full_queue_drops_only_that_client(
    hub: LiveHub, move: Any, clock: FakeClock
) -> None:
    slow, quick = hub.subscribe(LINE), hub.subscribe(LINE)

    for _ in range(100):
        clock.advance(0.1)
        move()
        await received(quick)

    assert slow.overflowed
    assert not quick.overflowed
    assert hub.subscriber_count(LINE) == 1
    assert len(await received(slow)) == 100


def test_each_change_is_serialized_once_per_line(clock: FakeClock, moved: Any) -> None:
    class CountingEncoder(JsonMessageEncoder):
        calls = 0

        def vehicle(self, position: Any) -> str:
            self.calls += 1
            return super().vehicle(position)

    encoder = CountingEncoder()
    hub = LiveHub(encoder, Activity(), clock)
    hub.open_lines([LINE])
    handler = EventHandler(hub)
    handler.handle(Channel.VEHICLES_MOVED, moved(clock.now()).to_json())
    assert encoder.calls == 0
    for _ in range(3):
        hub.subscribe(LINE)
    clock.advance(1)

    handler.handle(Channel.VEHICLES_MOVED, moved(clock.now()).to_json())

    assert encoder.calls == 1


def test_leaving_clients_are_forgotten(hub: LiveHub) -> None:
    client = hub.subscribe(LINE)

    hub.unsubscribe(client)
    hub.unsubscribe(client)

    assert hub.subscriber_count(LINE) == 0


def test_an_unknown_line_cannot_be_followed(hub: LiveHub) -> None:
    with pytest.raises(UnknownLineError):
        hub.subscribe("nope")


def test_activity_counts_the_whole_fleet(move: Any, activity: Activity, clock: FakeClock) -> None:
    start = clock.now()
    move()
    move(vehicle="BUS-2", line="nope")

    assert activity.active_vehicles(clock.now()) == 2
    assert activity.active_vehicles(start + timedelta(seconds=60)) == 0
    assert activity.last_movement_at == start


async def test_messages_carry_the_data_of_the_event_as_it_was(
    hub: LiveHub, clock: FakeClock, moved: Any, predicted: Any
) -> None:
    client = hub.subscribe(LINE)
    position, arrivals = moved(clock.now()), predicted(clock.now())
    EventHandler(hub).handle(Channel.VEHICLES_MOVED, position.to_json())
    EventHandler(hub).handle(Channel.ARRIVALS_PREDICTED, arrivals.to_json())

    _, vehicle_message, arrivals_message = await received(client)
    snapshot = (await received(hub.subscribe(LINE)))[0]

    sent = [json.loads(event.to_json())["data"] for event in (position, arrivals)]
    assert [vehicle_message["vehicle"], arrivals_message["arrivals"]] == sent
    assert [*snapshot["vehicles"], *snapshot["arrivals"]] == sent
