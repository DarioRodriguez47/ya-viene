"""The line stream of contracts/websocket."""

import asyncio
from contextlib import suppress

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from live.application.hub import LiveHub, UnknownLineError
from live.application.subscription import Subscription

UNKNOWN_LINE = 4404
TOO_SLOW = 1013
# A client that is not reading also delays the close frame; after this it is abandoned.
CLOSE_TIMEOUT_SECONDS = 30.0


def stream_router(hub: LiveHub) -> APIRouter:
    router = APIRouter()

    @router.websocket("/v1/lines/{line_id}/stream")
    async def stream(websocket: WebSocket, line_id: str) -> None:
        await websocket.accept()
        try:
            subscription = hub.subscribe(line_id)
        except UnknownLineError:
            await websocket.close(UNKNOWN_LINE)
            return
        try:
            await _serve(websocket, subscription)
        finally:
            hub.unsubscribe(subscription)

    return router


async def _serve(websocket: WebSocket, subscription: Subscription) -> None:
    """Until the client leaves or falls too far behind."""
    tasks = [
        asyncio.create_task(_send(websocket, subscription)),
        asyncio.create_task(_until_disconnected(websocket)),
        asyncio.create_task(subscription.wait_overflow()),
    ]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        # Unlike gather, wait leaves a cancellation of this handler as it was, so that whoever
        # cancelled it still recognises it.
        await asyncio.wait(tasks)
    if subscription.overflowed:
        await _close_slow(websocket)
        return
    with suppress(WebSocketDisconnect):
        for task in done:
            task.result()


async def _send(websocket: WebSocket, subscription: Subscription) -> None:
    while True:
        await websocket.send_text(await subscription.next_message())


async def _until_disconnected(websocket: WebSocket) -> None:
    """The client sends nothing; whatever arrives is ignored."""
    while (await websocket.receive())["type"] != "websocket.disconnect":
        pass


async def _close_slow(websocket: WebSocket) -> None:
    with suppress(TimeoutError, WebSocketDisconnect):
        async with asyncio.timeout(CLOSE_TIMEOUT_SECONDS):
            await websocket.close(TOO_SLOW)
