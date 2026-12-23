"""The `clock` topic as the store of the reference point of the clock (`ClockSet` messages, key `simulation`).

The topic has a single partition and is compacted: its last message is the current reference point. It is read once,
at start-up: the watermarks of partition 0 give the offset of the last message (high − 1), which is then read with a
short deadline. Kept thin on purpose: the logic of the clock lives in `clock.py`, tested without Kafka.
"""

import time
import uuid
from typing import Any

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

from simulator.clock import ClockReference
from simulator.messages import clock_set, decode_clock_set, encode

CLOCK_TOPIC = "clock"
CLOCK_KEY = b"simulation"
DEFAULT_TIMEOUT_SECONDS = 10.0


class ClockTopicError(RuntimeError):
    """The clock could not be read from or written to Kafka: the simulator does not start on a guessed time."""


class KafkaClockStore:
    """Reads and publishes the reference point of the clock in a compacted Kafka topic.

    `config` is the Kafka client configuration (bootstrap servers, address family); `producer` is the one of the
    simulator, so that it keeps a single producer.
    """

    def __init__(
        self,
        config: dict[str, Any],
        producer: Producer,
        topic: str = CLOCK_TOPIC,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self._config = config
        self._producer = producer
        self._topic = topic
        self._timeout = timeout
        # Kept for the lifetime of the store: an admin client garbage-collected too early cancels its pending requests.
        self._admin = AdminClient(config)

    @property
    def topic(self) -> str:
        return self._topic

    def exists(self) -> bool:
        # All the topics, not just this one: a metadata request naming a missing topic makes the broker create it
        # (auto.create.topics.enable), with the default cleanup policy instead of compaction.
        try:
            metadata = self._admin.list_topics(timeout=self._timeout)
        except KafkaException as error:
            raise ClockTopicError(f"Could not list the topics of Kafka: {error}") from error
        topic = metadata.topics.get(self._topic)
        return topic is not None and topic.error is None

    def create_if_missing(self) -> None:
        """Creates the topic, compacted and with a single partition, unless it exists already."""
        new_topic = NewTopic(self._topic, num_partitions=1, config={"cleanup.policy": "compact"})
        future = self._admin.create_topics([new_topic], operation_timeout=self._timeout)[self._topic]
        try:
            future.result(timeout=self._timeout)
        except KafkaException as error:
            if error.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
                raise ClockTopicError(f"Could not create the topic {self._topic}: {error}") from error

    def load(self) -> ClockReference | None:
        """The last reference point of the topic, or None when the topic is missing or empty."""
        if not self.exists():
            return None
        consumer = Consumer(
            self._config
            | {
                "group.id": f"simulator-clock-{uuid.uuid4()}",  # Offsets are assigned, never committed.
                "enable.auto.commit": False,
                "enable.partition.eof": True,
            }
        )
        try:
            partition = TopicPartition(self._topic, 0)
            low, high = consumer.get_watermark_offsets(partition, timeout=self._timeout)
            if high <= low:
                return None
            consumer.assign([TopicPartition(self._topic, 0, high - 1)])
            deadline = time.monotonic() + self._timeout
            while (remaining := deadline - time.monotonic()) > 0:
                message = consumer.poll(remaining)
                if message is None:
                    continue
                if message.error():
                    if message.error().code() == KafkaError._PARTITION_EOF:
                        break
                    raise ClockTopicError(f"Could not read the topic {self._topic}: {message.error()}")
                return decode_clock_set(message.value())
            raise ClockTopicError(f"The last message of the topic {self._topic} was not read in {self._timeout:g} s")
        except KafkaException as error:
            raise ClockTopicError(f"Could not read the topic {self._topic}: {error}") from error
        finally:
            consumer.close()

    def save(self, reference: ClockReference) -> None:
        """Publishes the reference point and waits for Kafka to acknowledge it."""
        self.create_if_missing()
        errors: list[KafkaError] = []
        self._producer.produce(
            self._topic,
            key=CLOCK_KEY,
            value=encode(clock_set(reference)),
            on_delivery=lambda error, _: errors.append(error) if error else None,
        )
        if self._producer.flush(self._timeout) > 0 or errors:
            raise ClockTopicError(f"The reference point was not delivered to {self._topic}: {errors or 'timeout'}")
