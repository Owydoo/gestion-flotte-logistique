"""Kafka messages, written by hand from contracts/schemas (code generation comes later)."""

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

TRUCK_POSITION_REPORTED = "TruckPositionReported"
TRUCK_POSITION_REPORTED_VERSION = 1


@dataclass(frozen=True)
class TruckPosition:
    truck_id: str
    latitude: float
    longitude: float


def _format_time(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def truck_position_reported(
    position: TruckPosition,
    simulated_time: datetime,
    message_id: uuid.UUID | None = None,
) -> dict:
    """Builds the TruckPositionReported envelope for a truck position."""
    return {
        "type": TRUCK_POSITION_REPORTED,
        "version": TRUCK_POSITION_REPORTED_VERSION,
        "id": str(message_id or uuid.uuid4()),
        "simulatedTime": _format_time(simulated_time),
        "data": {
            "truckId": position.truck_id,
            "latitude": position.latitude,
            "longitude": position.longitude,
        },
    }


def encode(message: dict) -> bytes:
    return json.dumps(message, separators=(",", ":")).encode("utf-8")


