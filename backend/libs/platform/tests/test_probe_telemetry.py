from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from yaviene_platform.http import SERVICE_TELEMETRY, install_health


async def test_health_probes_leave_no_trace() -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    app = FastAPI(telemetry={**SERVICE_TELEMETRY, "tracer_provider": provider})
    install_health(app)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://service") as client:
        await client.get("/health")
        probed = len(exporter.get_finished_spans())
        await client.get("/elsewhere")

    assert probed == 0
    assert exporter.get_finished_spans()
