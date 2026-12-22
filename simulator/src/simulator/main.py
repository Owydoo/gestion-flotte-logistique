"""Publishes the fixed position of one parked truck every 10 seconds."""

import argparse
import logging
import signal
import threading
from datetime import UTC, datetime

from confluent_kafka import Producer

from simulator.messages import TruckPosition, encode, truck_position_reported

POSITIONS_TOPIC = "tracking.positions"
PARKED_INTERVAL_SECONDS = 10.0

# One truck parked in Lyon (place Bellecour).
PARKED_TRUCK = TruckPosition(truck_id="truck-001", latitude=45.7578, longitude=4.8320)

log = logging.getLogger("simulator")


def publish_position(producer: Producer, position: TruckPosition) -> None:
    # No simulated clock yet: simulatedTime is the real time.
    message = truck_position_reported(position, simulated_time=datetime.now(UTC))
    producer.produce(POSITIONS_TOPIC, key=position.truck_id.encode("utf-8"), value=encode(message))
    producer.flush(10)
    log.info("Published %s for %s", message["id"], position.truck_id)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--interval", type=float, default=PARKED_INTERVAL_SECONDS)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    producer = Producer({"bootstrap.servers": args.bootstrap_servers, "client.id": "simulator"})

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    log.info("Publishing the position of %s every %.0f s to %s", PARKED_TRUCK.truck_id, args.interval, POSITIONS_TOPIC)
    while not stop.is_set():
        publish_position(producer, PARKED_TRUCK)
        stop.wait(args.interval)
    producer.flush(10)
    log.info("Simulator stopped")


if __name__ == "__main__":
    main()
