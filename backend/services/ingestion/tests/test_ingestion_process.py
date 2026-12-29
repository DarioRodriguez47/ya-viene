"""The service as its container runs it: a process of its own, not an app inside the test loop."""

import asyncio
import os
import socket
import sys

import httpx
import pytest
from redis.asyncio import Redis
from yaviene_platform.contracts import Channel
from yaviene_platform.partitions import partition_of, stream_name

pytestmark = pytest.mark.integration

STARTUP_SECONDS = 30
KEY = "secret-key"
VEHICLE = "BUS-001"
BATCH = {
    "positions": [
        {
            "vehicleId": VEHICLE,
            "tripId": "6f1c0b9e-1111-4222-8333-444455556666",
            "lineId": "trole-c1",
            "direction": "northbound",
            "recordedAt": "2026-01-01T00:00:00Z",
            "latitude": -0.21,
            "longitude": -78.5,
            "speedKmh": 20,
        }
    ]
}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def wait_until_healthy(client: httpx.AsyncClient) -> None:
    async with asyncio.timeout(STARTUP_SECONDS):
        while True:
            try:
                await client.get("/health")
                return
            except httpx.TransportError:
                await asyncio.sleep(0.1)


async def test_the_process_queues_a_batch(redis_client: Redis, redis_url: str) -> None:
    port = free_port()
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "ingestion",
        env={**os.environ, "REDIS_URL": redis_url, "DEVICE_KEY": KEY, "PORT": str(port)},
    )
    try:
        async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}") as client:
            await wait_until_healthy(client)
            # Twice, a refresh apart, so the monitor and the requests share the client.
            first = await client.post("/v1/positions", json=BATCH, headers={"X-Device-Key": KEY})
            await asyncio.sleep(1.5)
            second = await client.post("/v1/positions", json=BATCH, headers={"X-Device-Key": KEY})
        assert process.returncode is None
    finally:
        process.kill()
        await process.wait()

    assert (first.status_code, second.status_code) == (202, 202)
    stream = stream_name(Channel.POSITIONS_REPORTED, partition_of(VEHICLE))
    assert await redis_client.xlen(stream) == 2
