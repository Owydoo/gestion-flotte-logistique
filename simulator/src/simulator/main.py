"""Simulates a fleet of trucks driving between French cities and publishes their positions to Kafka."""

import argparse
import logging
import signal
import threading
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from confluent_kafka import Producer

from simulator.behaviour import TruckState
from simulator.cities import load_cities
from simulator.fleet import DEFAULT_FLEET_SIZE, DEFAULT_ID_PREFIX, DEFAULT_SEED, SimulatedTruck, generate_fleet
from simulator.messages import TruckPosition, encode, truck_position_reported
from simulator.routes import StraightLineRouteCalculator
from simulator.schedule import DEFAULT_DRIVING_INTERVAL_SECONDS, DEFAULT_PARKED_INTERVAL_SECONDS, PublishSchedule

POSITIONS_TOPIC = "tracking.positions"
SUMMARY_EVERY_SECONDS = 60.0

log = logging.getLogger("simulator")


def publish_position(producer: Producer, truck_id: str, state: TruckState, simulated_time: datetime) -> None:
    position = TruckPosition(truck_id, state.position.latitude, state.position.longitude)
    message = truck_position_reported(position, simulated_time=simulated_time)
    producer.produce(POSITIONS_TOPIC, key=truck_id.encode("utf-8"), value=encode(message))
    producer.poll(0)  # Serves delivery callbacks without blocking.
    log.debug("Published %s for %s at %.5f, %.5f", message.id, truck_id, position.latitude, position.longitude)


def _driving_in(states: dict[str, TruckState]) -> Callable[[str], bool]:
    return lambda truck_id: states[truck_id].driving


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--fleet-size", type=int, default=DEFAULT_FLEET_SIZE, help="number of simulated trucks")
    parser.add_argument(
        "--id-prefix",
        default=DEFAULT_ID_PREFIX,
        help="prefix of the truck ids (<prefix>-001, <prefix>-002…), also the Kafka keys",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="seed of the fleet: same seed, same fleet")
    parser.add_argument(
        "--driving-interval",
        type=float,
        default=DEFAULT_DRIVING_INTERVAL_SECONDS,
        help="real seconds between two positions of a driving truck",
    )
    parser.add_argument(
        "--parked-interval",
        type=float,
        default=DEFAULT_PARKED_INTERVAL_SECONDS,
        help="real seconds between two positions of a parked truck",
    )
    args = parser.parse_args(argv)
    if args.fleet_size < 1:
        parser.error("--fleet-size must be at least 1")
    if args.driving_interval <= 0 or args.parked_interval <= 0:
        parser.error("intervals must be positive")
    return args


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # IPv4 only: localhost first resolves to ::1, which Colima does not serve, and delays the first messages.
    producer = Producer(
        {"bootstrap.servers": args.bootstrap_servers, "client.id": "simulator", "broker.address.family": "v4"}
    )

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    cities = load_cities()
    # No simulated clock yet: simulated time is the real time.
    fleet: dict[str, SimulatedTruck] = {
        truck.truck_id: truck
        for truck in generate_fleet(
            size=args.fleet_size,
            id_prefix=args.id_prefix,
            seed=args.seed,
            cities=cities,
            route_calculator=StraightLineRouteCalculator(),
            start=datetime.now(UTC),
        )
    }
    ids = list(fleet)
    log.info(
        "Fleet of %d trucks (%s … %s, seed %d) in %d cities; positions every %.1f s driving, %.1f s parked, to %s",
        len(ids),
        ids[0],
        ids[-1],
        args.seed,
        len(cities),
        args.driving_interval,
        args.parked_interval,
        POSITIONS_TOPIC,
    )

    schedule = PublishSchedule(
        ids, start=time.monotonic(), driving_interval=args.driving_interval, parked_interval=args.parked_interval
    )
    published = 0
    next_summary = time.monotonic()  # A first summary at once, then every minute.
    while not stop.is_set():
        simulated_time = datetime.now(UTC)
        states = {truck_id: truck.state_at(simulated_time) for truck_id, truck in fleet.items()}
        driving = _driving_in(states)
        now = time.monotonic()
        for truck_id in schedule.due(now, driving):
            publish_position(producer, truck_id, states[truck_id], simulated_time)
            published += 1
        if now >= next_summary:
            on_the_road = sum(state.driving for state in states.values())
            log.info(
                "%d trucks driving, %d parked (%d positions published)", on_the_road, len(ids) - on_the_road, published
            )
            next_summary += SUMMARY_EVERY_SECONDS
        # Wakes up at least once per driving interval, so that a truck setting off is noticed in time.
        wake_up = min(schedule.next_due(driving), now + args.driving_interval)
        stop.wait(max(0.0, wake_up - time.monotonic()))
    producer.flush(10)
    log.info("Simulator stopped (%d positions published)", published)


if __name__ == "__main__":
    main()
