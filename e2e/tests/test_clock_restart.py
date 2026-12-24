"""The simulated clock resumes when the simulator restarts: the fleet keeps moving on the map.

The backend keeps, for each truck, the position with the latest simulated time and ignores older ones. If the clock
started again from the current time at each start, the positions published after a restart would look older than
the stored ones, and the truck would stay frozen on the map for about as long as the first run lasted.
"""

import uuid
from datetime import datetime

# Accelerated, so that the simulated time of the first run gets well ahead of the real time.
TIME_FACTOR = "20"
# With seed 7, the only truck of the fleet (rank 1, so on the road at start-up) leaves Pau, away from the other tests;
# its trip lasts about 7 real minutes at x20: it is still driving during the whole test.
SEED = "7"
STARTUP_TIMEOUT_SECONDS = 30.0
# Positions of the first run (one per second: the SSE stream pushes about one batch per second): about 15 s of run,
# so that a clock started again from the current time would keep the positions of the second run out of the stream
# for about 15 s.
FIRST_RUN_POSITIONS = 15
# Shorter than that freeze: positions arriving within it prove that the clock resumed.
AFTER_RESTART_TIMEOUT_SECONDS = 10.0


def test_after_a_restart_a_truck_on_the_road_keeps_moving_in_the_sse_stream(
    position_stream, run_simulator, clock_topic, truck_id, narrate
):
    # A clock topic of its own: the test never changes the clock of the `just up` fleet (topic `clock`).
    topic = f"e2e-clock-{uuid.uuid4()}"
    options = ("--clock-topic", topic, "--time-factor", TIME_FACTOR, "--seed", SEED)

    def of_the_truck(position) -> bool:
        return position["truckId"] == truck

    with run_simulator(truck_id, 1, *options) as [truck]:
        narrate(f"Started the real simulator for {truck} at x{TIME_FACTOR}, with its own clock topic {topic}")
        [first] = position_stream.wait_for(of_the_truck, timeout=STARTUP_TIMEOUT_SECONDS)
        positions = position_stream.wait_for(of_the_truck, count=FIRST_RUN_POSITIONS, timeout=STARTUP_TIMEOUT_SECONDS)
        narrate(f"{truck} drove: {FIRST_RUN_POSITIONS + 1} positions in the SSE stream; stopping the simulator")
    assert location(positions[-1]) != location(first), "The truck does not move before the restart"

    with run_simulator(truck_id, 1, *options):
        narrate("Restarted the simulator, with the same fleet and clock topic")
        [published_first, published_after_restart] = clock_topic.wait_for_clock_sets(topic, count=2)
        restart_time = published_after_restart.data.reference_simulated_time
        narrate(
            f"Clock published at each start: {published_first.data.reference_simulated_time:%H:%M:%S}, "
            f"then {restart_time:%H:%M:%S} (simulated times)"
        )

        assert restart_time >= max(reported_at(position) for position in positions), "The simulated time went back"

        # Positions published by the second run only: the first run may have left some in the stream.
        def of_the_truck_after_the_restart(position) -> bool:
            return of_the_truck(position) and reported_at(position) >= restart_time

        after_restart = position_stream.wait_for(
            of_the_truck_after_the_restart, count=2, timeout=AFTER_RESTART_TIMEOUT_SECONDS
        )
    narrate(f"The SSE stream pushed new positions of {truck} within {AFTER_RESTART_TIMEOUT_SECONDS:.0f} s")

    assert location(after_restart[0]) != location(after_restart[1]), "The truck does not move after the restart"
    narrate(
        f"{truck} keeps moving, and its simulated time went on: {positions[-1]['reportedAt']} before the restart, "
        f"{after_restart[-1]['reportedAt']} after"
    )


def reported_at(position) -> datetime:
    return datetime.fromisoformat(position["reportedAt"])


def location(position) -> tuple[float, float]:
    return position["latitude"], position["longitude"]
