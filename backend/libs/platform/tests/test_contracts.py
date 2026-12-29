import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from pydantic import ValidationError
from yaviene_platform.contracts import (
    CHANNEL_MODELS,
    ArrivalsPredicted,
    Channel,
    Event,
    PositionReported,
    VehicleData,
    VehicleMoved,
    arrivals_predicted_event,
    event_from_json,
    position_reported_event,
    vehicle_moved_event,
)

CONTRACTS = Path(__file__).parents[4] / "contracts" / "events"
NOON_MS = 1767268800000

Payloads = tuple[PositionReported, VehicleMoved, ArrivalsPredicted]
Mutation = Callable[[dict[str, Any]], None]


def validator(name: str) -> jsonschema.Draft202012Validator:
    schema = json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))
    checker = jsonschema.Draft202012Validator.FORMAT_CHECKER
    return jsonschema.Draft202012Validator(schema, format_checker=checker)


def events(payloads: Payloads) -> list[tuple[Channel, str, Event[Any]]]:
    fix, moved, predicted = payloads
    return [
        (Channel.POSITIONS_REPORTED, "position-reported", position_reported_event(fix)),
        (Channel.VEHICLES_MOVED, "vehicle-moved", vehicle_moved_event(moved)),
        (Channel.ARRIVALS_PREDICTED, "arrivals-predicted", arrivals_predicted_event(predicted)),
    ]


def is_valid_for_model(channel: Channel, document: dict[str, Any]) -> bool:
    try:
        event_from_json(channel, json.dumps(document))
    except ValidationError:
        return False
    return True


def test_models_and_schemas_agree_on_valid_events(sample_payloads: Payloads) -> None:
    for channel, schema, event in events(sample_payloads):
        document = json.loads(event.to_json())

        validator("envelope").validate(document)
        validator(schema).validate(document["data"])
        assert event_from_json(channel, event.to_json()) == event


def test_models_have_exactly_the_schema_properties(sample_payloads: Payloads) -> None:
    for _, schema, event in events(sample_payloads):
        declared = validator(schema).schema
        data = json.loads(event.to_json())["data"]

        assert set(data) == set(declared["properties"]) == set(declared["required"])


def set_value(key: str, value: object) -> Mutation:
    return lambda data: data.update({key: value})


def drop(key: str) -> Mutation:
    def mutate(data: dict[str, Any]) -> None:
        del data[key]

    return mutate


@pytest.mark.parametrize(
    "mutate",
    [
        drop("tripId"),
        set_value("unexpected", 1),
        set_value("vehicle_id", "BUS-001"),
        set_value("vehicleId", "bus 1"),
        set_value("lineId", "X"),
        set_value("tripId", "not-a-uuid"),
        set_value("direction", "eastbound"),
        set_value("recordedAt", "yesterday"),
        set_value("recordedAt", "2026-01-01T12:00:00"),
        set_value("latitude", 91),
        set_value("longitude", "-78.5"),
        set_value("speedKmh", 121),
    ],
)
def test_models_and_schemas_reject_the_same_data(
    sample_payloads: Payloads, mutate: Mutation
) -> None:
    document = json.loads(position_reported_event(sample_payloads[0]).to_json())
    mutate(document["data"])

    assert not validator("position-reported").is_valid(document["data"])
    assert not is_valid_for_model(Channel.POSITIONS_REPORTED, document)


@pytest.mark.parametrize(
    "mutate",
    [
        drop("occurredAt"),
        set_value("id", ""),
        set_value("version", 2),
        set_value("type", "vehicle.teleported"),
        set_value("extra", True),
    ],
)
def test_models_and_schemas_reject_the_same_envelopes(
    sample_payloads: Payloads, mutate: Mutation
) -> None:
    document = json.loads(position_reported_event(sample_payloads[0]).to_json())
    mutate(document)

    assert not validator("envelope").is_valid(document)
    assert not is_valid_for_model(Channel.POSITIONS_REPORTED, document)


def test_rejects_a_type_that_does_not_describe_the_data(sample_payloads: Payloads) -> None:
    document = json.loads(position_reported_event(sample_payloads[0]).to_json())
    document["type"] = "vehicle.moved"

    assert not is_valid_for_model(Channel.POSITIONS_REPORTED, document)


def test_ids_are_deterministic(sample_payloads: Payloads) -> None:
    ids = [event.id for _, _, event in events(sample_payloads)]

    assert ids == [f"BUS-001:{NOON_MS}", f"moved:BUS-001:{NOON_MS}", f"arrivals:BUS-001:{NOON_MS}"]


def test_every_channel_has_a_model() -> None:
    assert set(CHANNEL_MODELS) == set(Channel)
    assert all(issubclass(model, VehicleData) for model in CHANNEL_MODELS.values())
