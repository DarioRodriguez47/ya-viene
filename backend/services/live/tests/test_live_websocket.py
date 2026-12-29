import pytest
from fastapi import WebSocketDisconnect
from fastapi.testclient import TestClient
from live.application.hub import LiveHub
from live.domain.activity import Activity
from live.entrypoints.http import create_app
from live.entrypoints.websocket import stream_router
from live.infrastructure.encoding import JsonMessageEncoder
from yaviene_platform.testing import FakeClock

LINE = "trole-c1"


@pytest.fixture
def hub() -> LiveHub:
    hub = LiveHub(JsonMessageEncoder(), Activity(), FakeClock())
    hub.open_lines([LINE])
    return hub


def test_a_client_gets_a_snapshot_and_is_forgotten_when_it_leaves(hub: LiveHub) -> None:
    with TestClient(create_app(stream_router(hub))) as client:
        with client.websocket_connect(f"/v1/lines/{LINE}/stream") as socket:
            assert socket.receive_json()["type"] == "snapshot"
            assert hub.subscriber_count(LINE) == 1
            socket.send_text("ignored")

        assert client.get("/health").status_code == 200
    assert hub.subscriber_count(LINE) == 0


def test_being_cancelled_while_a_client_leaves_stays_quiet(hub: LiveHub) -> None:
    # The test client cancels the handler right after disconnecting, often in the middle of cleanup.
    with TestClient(create_app(stream_router(hub))) as client:
        for _ in range(100):
            with client.websocket_connect(f"/v1/lines/{LINE}/stream") as socket:
                socket.receive_json()

    assert hub.subscriber_count(LINE) == 0


def test_an_unknown_line_is_closed_with_4404(hub: LiveHub) -> None:
    client = TestClient(create_app(stream_router(hub)))

    with (
        client.websocket_connect("/v1/lines/nope/stream") as socket,
        pytest.raises(WebSocketDisconnect) as closed,
    ):
        socket.receive_text()

    assert closed.value.code == 4404
