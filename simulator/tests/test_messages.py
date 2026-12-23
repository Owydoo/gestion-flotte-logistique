import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError
from referencing import Registry, Resource

from simulator.clock import ClockReference
from simulator.messages import TruckPosition, clock_set, decode_clock_set, encode, truck_position_reported

SCHEMAS = Path(__file__).resolve().parents[2] / "contracts" / "schemas"


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def validator(name: str = "truck-position-reported.v1.schema.json") -> jsonschema.Validator:
    schemas = [load_schema(path.name) for path in SCHEMAS.glob("*.schema.json")]
    registry = Registry().with_resources([(schema["$id"], Resource.from_contents(schema)) for schema in schemas])
    return jsonschema.Draft7Validator(
        load_schema(name), registry=registry, format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER
    )


LYON = TruckPosition(truck_id="truck-001", latitude=45.7578, longitude=4.832)


def test_encodes_the_envelope_and_data():
    message_id = uuid.UUID("6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01")
    moment = datetime(2026, 12, 22, 10, 0, 0, tzinfo=UTC)

    message = truck_position_reported(LYON, simulated_time=moment, message_id=message_id)

    assert json.loads(encode(message)) == {
        "type": "TruckPositionReported",
        "version": 1,
        "id": "6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01",
        "simulatedTime": "2026-12-22T10:00:00Z",
        "data": {"truckId": "truck-001", "latitude": 45.7578, "longitude": 4.832},
    }


def test_produced_message_conforms_to_the_contract():
    """Contract test: the bytes sent to Kafka validate against contracts/schemas."""
    message = json.loads(encode(truck_position_reported(LYON, simulated_time=datetime.now(UTC))))

    validator("envelope.v1.schema.json").validate(message)
    validator().validate(message)


def test_generated_model_rejects_an_invalid_position():
    with pytest.raises(ValidationError):
        truck_position_reported(
            TruckPosition(truck_id="truck-001", latitude=123.0, longitude=4.832),
            simulated_time=datetime.now(UTC),
        )


def test_contract_rejects_an_invalid_position():
    message = json.loads(encode(truck_position_reported(LYON, simulated_time=datetime.now(UTC))))
    message["data"]["latitude"] = 123.0

    assert not validator().is_valid(message)


# --- ClockSet ---------------------------------------------------------------

CLOCK = ClockReference(
    simulated_time=datetime(2026, 12, 23, 18, 0, tzinfo=UTC),
    real_time=datetime(2026, 12, 23, 9, 0, tzinfo=UTC),
    speed=10.0,
)


def test_encodes_the_reference_point_of_the_clock():
    message_id = uuid.UUID("0b6b9a4e-58f4-4c55-9a52-7c0d1f6f6c11")

    assert json.loads(encode(clock_set(CLOCK, message_id=message_id))) == {
        "type": "ClockSet",
        "version": 1,
        "id": "0b6b9a4e-58f4-4c55-9a52-7c0d1f6f6c11",
        "simulatedTime": "2026-12-23T18:00:00Z",
        "data": {
            "referenceSimulatedTime": "2026-12-23T18:00:00Z",
            "referenceRealTime": "2026-12-23T09:00:00Z",
            "speed": 10.0,
        },
    }


def test_produced_clock_set_conforms_to_the_contract():
    """Contract test: the bytes sent to the clock topic validate against contracts/schemas."""
    message = json.loads(encode(clock_set(CLOCK)))

    validator("envelope.v1.schema.json").validate(message)
    validator("clock-set.v1.schema.json").validate(message)


def test_a_clock_set_is_read_back_as_the_same_reference_point():
    assert decode_clock_set(encode(clock_set(CLOCK))) == CLOCK


def test_a_paused_clock_conforms_to_the_contract():
    paused = ClockReference(CLOCK.simulated_time, CLOCK.real_time, speed=0)

    validator("clock-set.v1.schema.json").validate(json.loads(encode(clock_set(paused))))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("speed", -1),
        ("speed", "fast"),
        ("referenceRealTime", ["2026-12-23T09:00:00Z"]),
        ("referenceSimulatedTime", None),
    ],
)
def test_contract_rejects_an_invalid_clock_set(field, value):
    message = json.loads(encode(clock_set(CLOCK)))
    message["data"][field] = value

    assert not validator("clock-set.v1.schema.json").is_valid(message)
    with pytest.raises(ValidationError):
        decode_clock_set(json.dumps(message).encode("utf-8"))
