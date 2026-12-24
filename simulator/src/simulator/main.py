"""Simulates a fleet of trucks driving between French cities and publishes their positions to Kafka."""

import argparse
import logging
import signal
import threading
import time
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Protocol

from confluent_kafka import Producer

from simulator.behaviour import TruckState
from simulator.cities import Cities, load_cities
from simulator.clock import DEFAULT_TIME_FACTOR, SimulationClock, start_clock
from simulator.clock_topic import CLOCK_TOPIC, KafkaClockStore
from simulator.fleet import DEFAULT_FLEET_SIZE, DEFAULT_ID_PREFIX, DEFAULT_SEED, SimulatedTruck, generate_fleet
from simulator.messages import TruckPosition, encode, truck_position_reported
from simulator.road_routes import load_precomputed_routes
from simulator.routes import RouteCalculator, StraightLineRouteCalculator
from simulator.schedule import DEFAULT_DRIVING_INTERVAL_SECONDS, DEFAULT_PARKED_INTERVAL_SECONDS, PublishSchedule

POSITIONS_TOPIC = "tracking.positions"
SUMMARY_EVERY_SECONDS = 60.0
ROAD_ROUTES = "road"
STRAIGHT_ROUTES = "straight"

log = logging.getLogger("simulator")


class MessageProducer(Protocol):
    """The part of the Kafka producer the publication uses, so that tests replace it with a fake."""

    def produce(self, topic: str, key: bytes, value: bytes) -> None: ...

    def poll(self, timeout: float) -> int: ...


def publish_position(producer: MessageProducer, truck_id: str, state: TruckState, simulated_time: datetime) -> None:
    position = TruckPosition(truck_id, state.position.latitude, state.position.longitude)
    message = truck_position_reported(position, simulated_time=simulated_time)
    producer.produce(POSITIONS_TOPIC, key=truck_id.encode("utf-8"), value=encode(message))
    producer.poll(0)  # Serves delivery callbacks without blocking.
    log.debug("Published %s for %s at %.5f, %.5f", message.id, truck_id, position.latitude, position.longitude)


def _driving_in(states: dict[str, TruckState]) -> Callable[[str], bool]:
    return lambda truck_id: states[truck_id].driving


def publish_due(
    producer: MessageProducer,
    fleet: dict[str, SimulatedTruck],
    schedule: PublishSchedule,
    clock: SimulationClock,
    now: float,
) -> tuple[dict[str, TruckState], int]:
    """Publishes the trucks due at the real time `now`, in their state at the current simulated time.

    Returns the states of the whole fleet and the number of positions published.
    """
    simulated_time = clock.now()
    states = {truck_id: truck.state_at(simulated_time) for truck_id, truck in fleet.items()}
    due = schedule.due(now, _driving_in(states))
    for truck_id in due:
        publish_position(producer, truck_id, states[truck_id], simulated_time)
    return states, len(due)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--fleet-size", type=int, default=DEFAULT_FLEET_SIZE, help="number of simulated trucks")
    parser.add_argument(
        "--id-prefix",
        default=DEFAULT_ID_PREFIX,
        help="prefix of the truck ids (<prefix>-001, <prefix>-002…), also the Kafka keys; "
        "for a trial fleet next to `just up`, add --follow-clock",
    )
    parser.add_argument(
        "--routes",
        choices=[ROAD_ROUTES, STRAIGHT_ROUTES],
        default=ROAD_ROUTES,
        help="road routes precomputed from OSRM (default), or straight lines between cities",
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
    parser.add_argument(
        "--time-factor",
        type=float,
        default=DEFAULT_TIME_FACTOR,
        help="how many times faster than real time the simulated clock runs (10: ten simulated seconds per second); "
        "the clock read from the clock topic is resumed at this speed",
    )
    parser.add_argument(
        "--follow-clock",
        action="store_true",
        help="read the clock of the clock topic and follow it, at its own speed, without ever publishing to it "
        "(for a trial fleet or a test); --time-factor only serves when no clock was published yet",
    )
    parser.add_argument(
        "--clock-topic",
        default=CLOCK_TOPIC,
        help="topic of the reference point of the clock (compacted, created if missing); another one isolates a test",
    )
    args = parser.parse_args(argv)
    if args.fleet_size < 1:
        parser.error("--fleet-size must be at least 1")
    if args.driving_interval <= 0 or args.parked_interval <= 0:
        parser.error("intervals must be positive")
    if not args.time_factor > 0:
        parser.error("--time-factor must be positive")
    return args


def route_calculator_for(kind: str, cities: Cities) -> RouteCalculator:
    """Road routes precomputed from OSRM (the default), or straight lines (for tests and experiments)."""
    if kind == STRAIGHT_ROUTES:
        return StraightLineRouteCalculator()
    routes = load_precomputed_routes()
    routes.check_covers(cities)
    return routes


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    cities = load_cities()
    # Checked before connecting to Kafka: a missing route stops the simulator at once, with the pairs named.
    route_calculator = route_calculator_for(args.routes, cities)
    # IPv4 only: localhost first resolves to ::1, which Colima does not serve, and delays the first messages.
    kafka_config = {"bootstrap.servers": args.bootstrap_servers, "broker.address.family": "v4"}
    producer = Producer(kafka_config | {"client.id": "simulator"})

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    # One clock for the whole simulator: behaviours and messages follow it; publications stay in real time.
    # Resumed from the last reference point of the clock topic (then published), or followed with --follow-clock.
    clock_store = KafkaClockStore(kafka_config, producer, topic=args.clock_topic)
    reference, origin = start_clock(clock_store, speed=args.time_factor, follow=args.follow_clock)
    clock = SimulationClock(reference)
    log.info(
        "Clock: %s (topic %s), %s at speed x%g%s",
        origin,
        args.clock_topic,
        clock.now().isoformat(timespec="seconds"),
        clock.speed,
        "" if args.follow_clock else ", reference point published",
    )
    fleet: dict[str, SimulatedTruck] = {
        truck.truck_id: truck
        for truck in generate_fleet(
            size=args.fleet_size,
            id_prefix=args.id_prefix,
            seed=args.seed,
            cities=cities,
            route_calculator=route_calculator,
            start=clock.now(),
        )
    }
    ids = list(fleet)
    log.info(
        "Fleet of %d trucks (%s … %s, seed %d) in %d cities; "
        "positions every %.1f s driving, %.1f s parked (real seconds), to %s",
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
        now = time.monotonic()
        states, count = publish_due(producer, fleet, schedule, clock, now)
        published += count
        driving = _driving_in(states)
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
