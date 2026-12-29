"""The service as its container runs it: a process of its own, not an app inside the test loop."""

import asyncio
import os
import socket
import sys
from pathlib import Path

import httpx
import pytest

pytestmark = pytest.mark.integration

DATA_FILE = Path(__file__).parents[4] / "data" / "network.json"
STARTUP_SECONDS = 30


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def first_answer(url: str) -> httpx.Response:
    async with httpx.AsyncClient() as client, asyncio.timeout(STARTUP_SECONDS):
        while True:
            try:
                return await client.get(url)
            except httpx.TransportError:
                await asyncio.sleep(0.1)


async def test_the_process_serves_the_network(postgres_dsn: str) -> None:
    port = free_port()
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "network",
        env={
            **os.environ,
            "DATABASE_URL": postgres_dsn,
            "NETWORK_DATA_FILE": str(DATA_FILE),
            "PORT": str(port),
        },
    )
    try:
        response = await first_answer(f"http://127.0.0.1:{port}/v1/lines")
    finally:
        process.kill()
        await process.wait()

    assert response.status_code == 200
    assert len(response.json()) == 3
