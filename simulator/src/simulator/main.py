"""Drives one truck back and forth between Lyon and Grenoble and publishes its position every second."""

import argparse
import logging
import signal
import threading
import time
from datetime import UTC, datetime

from confluent_kafka import Producer

from simulator.messages import TruckPosition, encode, truck_position_reported
from simulator.routes import GRENOBLE, LYON, RoundTrip, StraightLineRouteCalculator

POSITIONS_TOPIC = "tracking.positions"
DRIVING_INTERVAL_SECONDS = 1.0
DRIVING_SPEED_KMH = 70.0
TRUCK_ID = "truck-001"

log = logging.getLogger("simulator")


def publish_position(producer: Producer, position: TruckPosition) -> None:
    # No simulated clock yet: simulatedTime is the real time.
    message = truck_position_reported(position, simulated_time=datetime.now(UTC))
    producer.produce(POSITIONS_TOPIC, key=position.truck_id.encode("utf-8"), value=encode(message))
    producer.poll(0)  # Serves delivery callbacks without blocking.
    log.debug("Published %s for %s at %.5f, %.5f", message.id, position.truck_id, position.latitude, position.longitude)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument(
        "--interval", type=float, default=DRIVING_INTERVAL_SECONDS, help="seconds between two positions"
    )
    parser.add_argument("--speed", type=float, default=DRIVING_SPEED_KMH, help="speed of the truck, in km/h")
    parser.add_argument("--truck-id", default=TRUCK_ID, help="identifier of the simulated truck (also the Kafka key)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    truck_id = args.truck_id

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    producer = Producer({"bootstrap.servers": args.bootstrap_servers, "client.id": "simulator"})

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    trip = RoundTrip(StraightLineRouteCalculator().route(LYON, GRENOBLE), speed_kmh=args.speed)
    log.info(
        "%s drives between %s and %s (%.0f km) at %.0f km/h; position every %.1f s to %s",
        truck_id,
        LYON.name,
        GRENOBLE.name,
        trip.route.length_km,
        args.speed,
        args.interval,
        POSITIONS_TOPIC,
    )

    # Real time, no simulated clock yet. Ticks are scheduled from the start so that they do not drift.
    started = time.monotonic()
    published = 0
    while not stop.is_set():
        point = trip.position_after(time.monotonic() - started)
        publish_position(producer, TruckPosition(truck_id, point.latitude, point.longitude))
        published += 1
        if published % 60 == 0:
            log.info("%s at %.5f, %.5f (%d positions published)", truck_id, point.latitude, point.longitude, published)
        stop.wait(max(0.0, started + published * args.interval - time.monotonic()))
    producer.flush(10)
    log.info("Simulator stopped")


if __name__ == "__main__":
    main()
