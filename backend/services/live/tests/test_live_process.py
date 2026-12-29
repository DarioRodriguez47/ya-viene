"""The service as its container runs it: a process of its own, not an app inside the test loop."""

import asyncio
import json
import os
import socket
import sys
from collections.abc import AsyncIterator
from dataclasses import asdict

import httpx
import pytest
from redis.asyncio import Redis
from websockets.asyncio.client import connect
from yaviene_platform.network import Line

pytestmark = pytest.mark.integration

STARTUP_SECONDS = 30
LINE = Line("trole-c1", "C1", "Trole C1", "trolebus", "S", "N", ())


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def answer_network(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """Just enough of the network service for the process to learn its lines."""
    request = await reader.readuntil(b"\r\n\r\n")
    path = request.split()[1].decode()
    body = json.dumps([{"id": LINE.id}] if path == "/v1/lines" else asdict(LINE)).encode()
    writer.write(
        b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n"
        + f"Content-Length: {len(body)}\r\n\r\n".encode()
        + body
    )
    await writer.drain()
    writer.close()


@pytest.fixture
async def network_url() -> AsyncIterator[str]:
    server = await asyncio.start_server(answer_network, "127.0.0.1", 0)
    async with server:
        yield f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"


async def first_answer(url: str) -> httpx.Response:
    async with httpx.AsyncClient() as client, asyncio.timeout(STARTUP_SECONDS):
        while True:
            try:
                return await client.get(url)
            except httpx.TransportError:
                await asyncio.sleep(0.1)


async def test_the_process_serves_health_and_a_snapshot(
    redis_url: str, redis_client: Redis, network_url: str
) -> None:
    port = free_port()
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "live",
        env={**os.environ, "REDIS_URL": redis_url, "NETWORK_URL": network_url, "PORT": str(port)},
    )
    try:
        health = await first_answer(f"http://127.0.0.1:{port}/health")
        stream = f"ws://127.0.0.1:{port}/v1/lines/{LINE.id}/stream"
        async with asyncio.timeout(10), connect(stream) as client:
            snapshot = json.loads(await client.recv())
    finally:
        process.kill()
        await process.wait()

    assert health.status_code == 200
    assert snapshot["type"] == "snapshot"
