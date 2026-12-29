"""OpenTelemetry setup and trace propagation through event envelopes."""

import os
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from opentelemetry import metrics, trace
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from yaviene_platform.contracts import Event, VehicleData

ENDPOINT_VARIABLE = "OTEL_EXPORTER_OTLP_ENDPOINT"

_propagator = TraceContextTextMapPropagator()


def enabled() -> bool:
    """An empty endpoint counts as none, so that Compose can always pass the variable."""
    return bool(os.environ.get(ENDPOINT_VARIABLE))


def configure(service_name: str) -> None:
    """Export traces and metrics, only when a collector endpoint is configured."""
    if not enabled():
        return
    resource = Resource.create({SERVICE_NAME: service_name})
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)
    reader = PeriodicExportingMetricReader(OTLPMetricExporter())
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))


def inject_traceparent[T: VehicleData](event: Event[T]) -> Event[T]:
    """Stamp the current trace on an event that does not carry one yet."""
    carrier: dict[str, str] = {}
    _propagator.inject(carrier)
    if event.traceparent or "traceparent" not in carrier:
        return event
    return event.model_copy(update={"traceparent": carrier["traceparent"]})


@contextmanager
def position_spans[T: VehicleData](
    tracer: trace.Tracer, name: str, events: Sequence[Event[T]]
) -> Iterator[list[Event[T]]]:
    """Give each event derived from a traced one its own span, so that every hop shows in it.

    The events returned carry the context of those spans. An event without a trace is returned
    as it is, which is all of them when telemetry is off.
    """
    spans: list[trace.Span] = []
    try:
        yield [_continue_trace(tracer, name, event, spans) for event in events]
    finally:
        for span in spans:
            span.end()


def _continue_trace[T: VehicleData](
    tracer: trace.Tracer, name: str, event: Event[T], spans: list[trace.Span]
) -> Event[T]:
    if not event.traceparent:
        return event
    span = tracer.start_span(
        name,
        context=extract_context(event),
        kind=trace.SpanKind.PRODUCER,
        attributes={"vehicle.id": event.data.vehicle_id},
    )
    spans.append(span)
    carrier: dict[str, str] = {}
    _propagator.inject(carrier, context=trace.set_span_in_context(span))
    return event.model_copy(update={"traceparent": carrier.get("traceparent", event.traceparent)})


def extract_context[T: VehicleData](event: Event[T]) -> Context:
    carrier = {"traceparent": event.traceparent} if event.traceparent else {}
    return _propagator.extract(carrier)


def span_links[T: VehicleData](events: Sequence[Event[T]]) -> list[trace.Link]:
    """Links from a batch to the traces that produced its events."""
    contexts = (
        trace.get_current_span(extract_context(event)).get_span_context() for event in events
    )
    return [trace.Link(context) for context in contexts if context.is_valid]
