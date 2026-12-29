import asyncio
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg
import uvicorn
from fastapi import FastAPI
from yaviene_platform import telemetry

from network.entrypoints.http import create_app
from network.infrastructure.data_file import read_lines
from network.infrastructure.postgres import PostgresNetworkRepository, migrate
from network.settings import Settings


def build_app(settings: Settings) -> FastAPI:
    pool = asyncpg.create_pool(settings.database_url, min_size=1, max_size=5)
    repository = PostgresNetworkRepository(pool)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with pool:
            await migrate(pool)
            await repository.replace(read_lines(settings.network_data_file))
            yield

    return create_app(repository, lifespan=lifespan)


async def serve(settings: Settings) -> None:
    # The pool belongs to the loop that creates it, so the server must run on this same loop.
    server = uvicorn.Server(
        uvicorn.Config(build_app(settings), host="0.0.0.0", port=settings.port, access_log=False)
    )
    await server.serve()
    if not server.started:
        sys.exit("the service could not start")


def run() -> None:
    telemetry.configure("network")
    asyncio.run(serve(Settings()))
