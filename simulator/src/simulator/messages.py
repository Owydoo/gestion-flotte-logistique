"""Builds and serializes Kafka messages with the models generated from contracts/schemas."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from simulator.generated.truck_position_reported_v1_schema import Data, TruckPositionReported


@dataclass(frozen=True)
class TruckPosition:
    """Position of a simulated truck (simulator state, not a message)."""

    truck_id: str
    latitude: float
    longitude: float


def truck_position_reported(
    position: TruckPosition,
    simulated_time: datetime,
    message_id: uuid.UUID | None = None,
) -> TruckPositionReported:
    """Builds the TruckPositionReported message for a truck position."""
    return TruckPositionReported(
        id=message_id or uuid.uuid4(),
        simulated_time=simulated_time,
        data=Data(truck_id=position.truck_id, latitude=position.latitude, longitude=position.longitude),
    )


def encode(message: TruckPositionReported) -> bytes:
    """Serializes a message to JSON with the field names of the contract (camelCase)."""
    return message.model_dump_json(by_alias=True).encode("utf-8")
