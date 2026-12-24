"""Builds and serializes Kafka messages with the models generated from contracts/schemas."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel

from simulator.clock import ClockReference
from simulator.generated.clock_set_v1_schema import ClockSet
from simulator.generated.clock_set_v1_schema import Data as ClockSetData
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


def clock_set(reference: ClockReference, message_id: uuid.UUID | None = None) -> ClockSet:
    """Builds the ClockSet message for a reference point of the clock; its simulated time is the reference one."""
    return ClockSet(
        id=message_id or uuid.uuid4(),
        simulated_time=reference.simulated_time,
        data=ClockSetData(
            reference_simulated_time=reference.simulated_time,
            reference_real_time=reference.real_time,
            speed=reference.speed,
        ),
    )


def decode_clock_set(value: bytes) -> ClockReference:
    """Reads the reference point of a ClockSet message; raises pydantic.ValidationError when it breaks the contract."""
    data = ClockSet.model_validate_json(value).data
    return ClockReference(
        simulated_time=data.reference_simulated_time, real_time=data.reference_real_time, speed=data.speed
    )


def encode(message: BaseModel) -> bytes:
    """Serializes a message to JSON with the field names of the contract (camelCase)."""
    return message.model_dump_json(by_alias=True).encode("utf-8")
