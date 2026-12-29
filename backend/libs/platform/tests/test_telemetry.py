import pytest
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from yaviene_platform import telemetry


def test_stays_off_without_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(telemetry.ENDPOINT_VARIABLE, raising=False)
    installed: list[object] = []
    monkeypatch.setattr(trace, "set_tracer_provider", installed.append)

    telemetry.configure("tracking")

    assert installed == []


def test_an_empty_endpoint_counts_as_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(telemetry.ENDPOINT_VARIABLE, "")
    installed: list[object] = []
    monkeypatch.setattr(trace, "set_tracer_provider", installed.append)

    telemetry.configure("tracking")

    assert installed == []


def test_the_standard_sampler_variables_are_honoured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(telemetry.ENDPOINT_VARIABLE, "http://localhost:9")
    monkeypatch.setenv("OTEL_TRACES_SAMPLER", "parentbased_traceidratio")
    monkeypatch.setenv("OTEL_TRACES_SAMPLER_ARG", "0.25")
    installed: list[TracerProvider] = []
    monkeypatch.setattr(trace, "set_tracer_provider", installed.append)
    monkeypatch.setattr(telemetry.metrics, "set_meter_provider", lambda _: None)

    telemetry.configure("tracking")

    assert "TraceIdRatioBased{0.25}" in installed[0].sampler.get_description()


def test_turns_on_with_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(telemetry.ENDPOINT_VARIABLE, "http://localhost:9")
    installed: list[object] = []
    monkeypatch.setattr(trace, "set_tracer_provider", installed.append)
    monkeypatch.setattr(telemetry.metrics, "set_meter_provider", installed.append)

    telemetry.configure("tracking")

    assert len(installed) == 2
