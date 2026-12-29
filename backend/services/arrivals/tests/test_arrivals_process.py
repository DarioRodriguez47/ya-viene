"""The service as its container runs it: a process of its own, not an app inside the test loop."""

import asyncio
import os
import socket
import sys

import httpx
import pytest

pytestmark = pytest.mark.integration

STARTUP_SECONDS = 30


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def first_answer(client: httpx.AsyncClient, url: str) -> httpx.Response:
    async with asyncio.timeout(STARTUP_SECONDS):
        while True:
            try:
                return await client.get(url)
            except httpx.TransportError:
                await asyncio.sleep(0.1)


async def test_the_process_serves_health_and_accuracy(postgres_dsn: str, redis_url: str) -> None:
    port = free_port()
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "arrivals",
        env={
            **os.environ,
            "DATABASE_URL": postgres_dsn,
            "REDIS_URL": redis_url,
            # Nobody listens here: the API must answer while the consumer waits for the network.
            "NETWORK_URL": f"http://127.0.0.1:{free_port()}",
            "PORT": str(port),
        },
    )
    base = f"http://127.0.0.1:{port}"
    try:
        async with httpx.AsyncClient() as client:
            health = await first_answer(client, f"{base}/health")
            accuracy = await client.get(f"{base}/v1/accuracy")
    finally:
        process.kill()
        await process.wait()

    assert health.status_code == 200
    assert accuracy.status_code == 200
