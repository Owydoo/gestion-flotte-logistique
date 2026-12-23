"""Smoke test: the real simulator, Kafka and the backend work together."""

import signal
import subprocess
import sys
from collections.abc import Iterator

import pytest

SIMULATOR_TIMEOUT_SECONDS = 30.0
FLEET_SIZE = 3


@pytest.fixture
def running_simulator(truck_id, kafka_bootstrap_servers) -> Iterator[list[str]]:
    """Runs the real simulator (the simulator package, installed in this project) for a small fleet of its own.

    A dedicated id prefix (`e2e-<uuid>`) lets the test run next to the fleet started by `just up` (truck-001…020).
    Yields the ids of the trucks. The simulator is stopped in every case, first with SIGTERM (it flushes and exits),
    then killed.
    """
    id_prefix = truck_id
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "simulator.main",
            "--id-prefix",
            id_prefix,
            "--fleet-size",
            str(FLEET_SIZE),
            "--bootstrap-servers",
            kafka_bootstrap_servers,
            "--driving-interval",
            "0.5",
            "--parked-interval",
            "1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        yield [f"{id_prefix}-{rank:03d}" for rank in range(1, FLEET_SIZE + 1)]
    finally:
        process.send_signal(signal.SIGTERM)
        try:
            output, _ = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate()
        print(f"Simulator output:\n{output}")  # Shown by pytest when the test fails.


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
