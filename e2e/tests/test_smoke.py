"""Smoke test: the real simulator, Kafka and the backend work together."""

import signal
import subprocess
import sys
from collections.abc import Iterator

import pytest

SIMULATOR_TIMEOUT_SECONDS = 30.0


@pytest.fixture
def running_simulator(truck_id, kafka_bootstrap_servers) -> Iterator[str]:
    """Runs the real simulator (the simulator package, installed in this project) for a truck of its own.

    A dedicated truck id lets the test run next to the simulator started by `just up` (truck-001).
    The simulator is stopped in every case, first with SIGTERM (it flushes and exits), then killed.
    """
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "simulator.main",
            "--truck-id",
            truck_id,
            "--bootstrap-servers",
            kafka_bootstrap_servers,
            "--interval",
            "0.5",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        yield truck_id
    finally:
        process.send_signal(signal.SIGTERM)
        try:
            output, _ = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate()
        print(f"Simulator output:\n{output}")  # Shown by pytest when the test fails.


def test_positions_of_the_real_simulator_reach_the_sse_stream(position_stream, running_simulator, narrate):
    narrate(f"Started the real simulator for {running_simulator} (it drives from Lyon)")

    # Generous timeout: the simulator starts in a new Python process, and its first connection to Kafka on
    # localhost may first try IPv6 (::1) for a few seconds.
    positions = position_stream.wait_for(
        lambda position: position["truckId"] == running_simulator, count=3, timeout=SIMULATOR_TIMEOUT_SECONDS
    )
    narrate("The SSE stream pushed 3 of its positions, and they differ: the truck drives")

    # The truck drives: its position changes from one event to the next.
    assert len({(position["latitude"], position["longitude"]) for position in positions}) > 1
