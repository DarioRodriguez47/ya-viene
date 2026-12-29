import pytest
from opentelemetry import trace
from yaviene_platform import telemetry


def test_stays_off_without_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(telemetry.ENDPOINT_VARIABLE, raising=False)
    installed: list[object] = []
    monkeypatch.setattr(trace, "set_tracer_provider", installed.append)

    telemetry.configure("tracking")

    assert installed == []


def test_turns_on_with_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(telemetry.ENDPOINT_VARIABLE, "http://localhost:9")
    installed: list[object] = []
    monkeypatch.setattr(trace, "set_tracer_provider", installed.append)
    monkeypatch.setattr(telemetry.metrics, "set_meter_provider", installed.append)

    telemetry.configure("tracking")

    assert len(installed) == 2
