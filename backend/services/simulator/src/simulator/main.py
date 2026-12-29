import asyncio
import logging

import httpx
from yaviene_platform import telemetry
from yaviene_platform.clock import SystemClock
from yaviene_platform.network_client import NetworkClient

from simulator.application.report_fleet import Pace, ReportFleet
from simulator.domain.fleet import create_fleet
from simulator.domain.signal import SignalRates
from simulator.infrastructure.ingestion import IngestionClient
from simulator.infrastructure.routes import driven_line
from simulator.settings import Settings

_REQUEST_TIMEOUT_SECONDS = 5.0


async def serve(settings: Settings) -> None:
    clock = SystemClock()
    # Built before waiting for the network, so impossible rates stop the process at once.
    rates = SignalRates(
        noise_meters=settings.noise_meters,
        loss=settings.loss_rate,
        late=settings.late_rate,
        duplicate=settings.duplicate_rate,
    )
    lines = await NetworkClient(settings.network_url, clock=clock).load()
    fleet = create_fleet(
        [driven_line(line) for line in lines],
        rates,
        settings.seed,
        clock,
        settings.buses_per_direction,
    )
    async with httpx.AsyncClient(
        base_url=settings.ingestion_url, timeout=_REQUEST_TIMEOUT_SECONDS
    ) as client:
        sink = IngestionClient(client, settings.device_key.get_secret_value())
        pace = Pace(report_seconds=settings.report_seconds)
        await ReportFleet(fleet, sink, clock, pace).run()


def run() -> None:
    settings = Settings()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # One line per posted batch would bury the warnings.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    telemetry.configure("simulator")
    asyncio.run(serve(settings))
