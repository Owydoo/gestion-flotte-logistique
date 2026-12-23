"""Smoke test: the real simulator, Kafka and the backend work together."""

from collections.abc import Iterator

import pytest

SIMULATOR_TIMEOUT_SECONDS = 30.0
FLEET_SIZE = 3


@pytest.fixture
def running_simulator(truck_id, run_simulator) -> Iterator[list[str]]:
    """The real simulator for a small fleet of its own (`e2e-<uuid>-001…003`).

    It follows the shared clock (`--follow-clock`): it reads it, but never publishes to it, so that the clock of
    the `just up` fleet is left as it is.
    """
    with run_simulator(
        truck_id, FLEET_SIZE, "--follow-clock", "--driving-interval", "0.5", "--parked-interval", "1"
    ) as trucks:
        yield trucks


def test_the_real_simulator_fleet_reaches_the_sse_stream_and_moves(position_stream, running_simulator, narrate):
    narrate(f"Started the real simulator for {FLEET_SIZE} trucks: {running_simulator[0]} to …-{FLEET_SIZE:03d}")

    # Each truck counts once: parked trucks do not move, so the stream may push each of them only once.
    first_positions: dict[str, tuple[float, float]] = {}

    def first_position_of_a_fleet_truck(position) -> bool:
        truck = position["truckId"]
        if truck not in running_simulator or truck in first_positions:
            return False
        first_positions[truck] = (position["latitude"], position["longitude"])
        return True

    # Generous timeout: the simulator starts in a new Python process before connecting to Kafka.
    positions = position_stream.wait_for(
        first_position_of_a_fleet_truck, count=FLEET_SIZE, timeout=SIMULATOR_TIMEOUT_SECONDS
    )
    narrate(f"The SSE stream pushed a position for each of the {FLEET_SIZE} trucks")
    assert sorted(position["truckId"] for position in positions) == running_simulator

    # Half of the fleet starts on the road (trucks of odd rank): at 70 km/h, they move about 20 m every second.
    def a_fleet_truck_that_moved(position) -> bool:
        truck = position["truckId"]
        return truck in first_positions and (position["latitude"], position["longitude"]) != first_positions[truck]

    moved = position_stream.wait_for(a_fleet_truck_that_moved, timeout=SIMULATOR_TIMEOUT_SECONDS)[0]
    narrate(f"{moved['truckId']} moved: the SSE stream pushed a new position for it, on its way to another city")
