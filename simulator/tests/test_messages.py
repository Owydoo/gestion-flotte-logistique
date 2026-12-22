import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import jsonschema
from referencing import Registry, Resource

from simulator.messages import TruckPosition, encode, truck_position_reported

SCHEMAS = Path(__file__).resolve().parents[2] / "contracts" / "schemas"


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def validator() -> jsonschema.Validator:
    envelope = load_schema("envelope.v1.schema.json")
    position = load_schema("truck-position-reported.v1.schema.json")
    registry = Registry().with_resources(
        [(schema["$id"], Resource.from_contents(schema)) for schema in (envelope, position)]
    )
    return jsonschema.Draft7Validator(
        position, registry=registry, format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER
    )


LYON = TruckPosition(truck_id="truck-001", latitude=45.7578, longitude=4.832)


def test_builds_the_envelope_and_data():
    message_id = uuid.UUID("6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01")
    moment = datetime(2026, 12, 22, 10, 0, 0, tzinfo=UTC)

    message = truck_position_reported(LYON, simulated_time=moment, message_id=message_id)

    assert message == {
        "type": "TruckPositionReported",
        "version": 1,
        "id": "6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01",
        "simulatedTime": "2026-12-22T10:00:00.000Z",
        "data": {"truckId": "truck-001", "latitude": 45.7578, "longitude": 4.832},
    }


def test_message_conforms_to_the_contract():
    message = json.loads(encode(truck_position_reported(LYON, simulated_time=datetime.now(UTC))))

    validator().validate(message)


def test_contract_rejects_an_invalid_position():
    message = truck_position_reported(
        TruckPosition(truck_id="truck-001", latitude=123.0, longitude=4.832),
        simulated_time=datetime.now(UTC),
    )

    assert not validator().is_valid(message)
