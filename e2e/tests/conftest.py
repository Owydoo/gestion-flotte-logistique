"""Black-box access to the running environment (`just up`): Kafka, REST API and SSE stream of the backend.

Endpoints come from environment variables, with the defaults of the local environment:
E2E_KAFKA_BOOTSTRAP_SERVERS (localhost:9092) and E2E_BACKEND_URL (http://localhost:8080).
"""

import contextlib
import os
import queue
import signal
import subprocess
import sys
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Self

import httpx
import pytest
from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient
from httpx_sse import connect_sse
from simulator.generated.clock_set_v1_schema import ClockSet
from simulator.generated.truck_position_reported_v1_schema import Data, TruckPositionReported

KAFKA_BOOTSTRAP_SERVERS = os.environ.get("E2E_KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
BACKEND_URL = os.environ.get("E2E_BACKEND_URL", "http://localhost:8080").rstrip("/")
# IPv4 only, as `just tail` does: Docker (Colima) publishes Kafka on 127.0.0.1, and the failed attempts
# on ::1 (localhost) delay the first messages by several seconds.
KAFKA_CONFIG = {"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS, "broker.address.family": "v4"}
POSITIONS_TOPIC = "tracking.positions"
POSITIONS_URL = f"{BACKEND_URL}/api/tracking/positions"
STREAM_URL = f"{BACKEND_URL}/api/tracking/positions/stream"

# How long a position may take to go through Kafka and the backend (the SSE stream sends about once per second).
DELIVERY_TIMEOUT_SECONDS = 10.0
ENVIRONMENT_CHECK_TIMEOUT_SECONDS = 5.0

Position = dict  # An item of the REST API and of the SSE stream: truckId, latitude, longitude, reportedAt.


# --- Narration --------------------------------------------------------------
#
# Each test tells in a few plain lines what it does, with the time elapsed since its start. The lines are printed
# under the result of the test, so that `just e2e` reads like a short report rather than a row of dots.

_NARRATION = pytest.StashKey[list[str]]()


@pytest.fixture
def narrate(request: pytest.FixtureRequest) -> Callable[[str], None]:
    """Records one step of the test, in plain words."""
    start = time.monotonic()
    steps: list[str] = []
    request.node.stash[_NARRATION] = steps
    return lambda step: steps.append(f"{time.monotonic() - start:4.1f} s  {step}")


def pytest_report_teststatus(report: pytest.TestReport, config: pytest.Config):
    """Prints the steps of a test once it has run (after its PASSED / FAILED line)."""
    if report.when == "teardown":
        terminal = config.pluginmanager.get_plugin("terminalreporter")
        for step in getattr(report, "narration", []):
            terminal.write_line(f"      {step}")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    report = yield
    if report.when == "teardown":
        report.narration = item.stash.get(_NARRATION, [])
    return report


# --- Environment ------------------------------------------------------------


@pytest.fixture(scope="session", autouse=True)
def running_environment() -> None:
    """Stops the whole run at once, with a clear message, when the environment is not running.

    `just e2e` is meant to be run on purpose against a running environment: a missing backend or Kafka
    is an error, not a reason to skip.
    """
    problems = [problem for problem in (_backend_problem(), _kafka_problem()) if problem]
    if problems:
        pytest.exit(
            "The environment is not running: "
            + "; ".join(problems)
            + ". Start it with `just up`, then run `just e2e`.",
            returncode=1,
        )


def _backend_problem() -> str | None:
    try:
        httpx.get(POSITIONS_URL, timeout=ENVIRONMENT_CHECK_TIMEOUT_SECONDS).raise_for_status()
    except httpx.HTTPError as error:
        return f"backend not reachable at {BACKEND_URL} ({error.__class__.__name__}: {error})"
    return None


def _kafka_problem() -> str | None:
    # log_level 0 keeps librdkafka from printing its connection errors: the message below says it all.
    admin = AdminClient(KAFKA_CONFIG | {"log_level": 0})
    try:
        admin.list_topics(timeout=ENVIRONMENT_CHECK_TIMEOUT_SECONDS)
    except KafkaException as error:
        return f"Kafka not reachable at {KAFKA_BOOTSTRAP_SERVERS} ({error.args[0].str()})"
    return None


@pytest.fixture(scope="session")
def kafka_bootstrap_servers() -> str:
    return KAFKA_BOOTSTRAP_SERVERS


# --- Test data --------------------------------------------------------------


@pytest.fixture
def truck_id() -> str:
    """A truck unknown to the backend, so that tests do not depend on each other nor on the simulator."""
    return f"e2e-{uuid.uuid4()}"


# --- Kafka ------------------------------------------------------------------


class PositionPublisher:
    """Plays the simulator: publishes TruckPositionReported messages built with the models generated from contracts/."""

    def __init__(self, producer: Producer) -> None:
        self._producer = producer

    def publish(self, truck_id: str, latitude: float, longitude: float) -> TruckPositionReported:
        message = TruckPositionReported(
            id=uuid.uuid4(),
            simulated_time=datetime.now(UTC),
            data=Data(truck_id=truck_id, latitude=latitude, longitude=longitude),
        )
        errors = []
        self._producer.produce(
            POSITIONS_TOPIC,
            key=truck_id.encode("utf-8"),
            value=message.model_dump_json(by_alias=True).encode("utf-8"),
            on_delivery=lambda error, _: errors.append(error) if error else None,
        )
        remaining = self._producer.flush(DELIVERY_TIMEOUT_SECONDS)
        assert remaining == 0 and not errors, f"Message not delivered to Kafka: {errors or 'timeout'}"
        return message


@pytest.fixture(scope="session")
def publisher() -> Iterator[PositionPublisher]:
    producer = Producer(KAFKA_CONFIG | {"client.id": "e2e-tests"})
    yield PositionPublisher(producer)
    producer.flush(DELIVERY_TIMEOUT_SECONDS)


class ClockTopic:
    """Reads the reference points of the clock (`ClockSet`) published in a clock topic of a test."""

    def wait_for_clock_sets(self, topic: str, count: int, timeout: float = DELIVERY_TIMEOUT_SECONDS) -> list[ClockSet]:
        """Waits until the topic holds `count` messages (from its start), and returns them all."""
        consumer = Consumer(
            KAFKA_CONFIG | {"group.id": f"e2e-{uuid.uuid4()}", "enable.auto.commit": False, "log_level": 0}
        )
        deadline = time.monotonic() + timeout
        try:
            while True:
                try:
                    low, high = consumer.get_watermark_offsets(TopicPartition(topic, 0), timeout=1.0)
                except KafkaException:
                    low, high = 0, 0  # The topic does not exist yet.
                if high - low >= count:
                    break
                if time.monotonic() >= deadline:
                    pytest.fail(f"{high - low}/{count} message(s) in the topic {topic} after {timeout:.0f} s")
                time.sleep(0.2)
            consumer.assign([TopicPartition(topic, 0, low)])
            clock_sets: list[ClockSet] = []
            while len(clock_sets) < high - low:
                message = consumer.poll(max(0.1, deadline - time.monotonic()))
                if message is None:
                    pytest.fail(f"Could not read the messages of the topic {topic}")
                if not message.error():
                    clock_sets.append(ClockSet.model_validate_json(message.value()))
            return clock_sets
        finally:
            consumer.close()


@pytest.fixture(scope="session")
def clock_topic() -> ClockTopic:
    return ClockTopic()


# --- Real simulator ---------------------------------------------------------

SIMULATOR_STOP_TIMEOUT_SECONDS = 15.0


@contextlib.contextmanager
def real_simulator(id_prefix: str, fleet_size: int, *options: str) -> Iterator[list[str]]:
    """Runs the real simulator (the simulator package, installed in this project) for a small fleet of its own.

    A dedicated id prefix (`e2e-<uuid>`) lets it run next to the fleet started by `just up` (truck-001…020). Callers
    pass `--follow-clock`, or a clock topic of their own (`--clock-topic`), so that the clock of the `just up` fleet
    is never changed. Yields the ids of the trucks. The simulator is stopped in every case, first with SIGTERM (it
    flushes and exits), then killed; its output is printed, and shown by pytest when the test fails.
    """
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "simulator.main",
            "--id-prefix",
            id_prefix,
            "--fleet-size",
            str(fleet_size),
            "--bootstrap-servers",
            KAFKA_BOOTSTRAP_SERVERS,
            *options,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        yield [f"{id_prefix}-{rank:03d}" for rank in range(1, fleet_size + 1)]
    finally:
        process.send_signal(signal.SIGTERM)
        try:
            output, _ = process.communicate(timeout=SIMULATOR_STOP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate()
        print(f"Simulator output ({id_prefix}):\n{output}")


@pytest.fixture(scope="session")
def run_simulator() -> Callable[..., contextlib.AbstractContextManager[list[str]]]:
    """`run_simulator(id_prefix, fleet_size, *options)`: a context manager running the real simulator."""
    return real_simulator


# --- REST API ---------------------------------------------------------------


class PositionsApi:
    """GET /api/tracking/positions."""

    def wait_for(self, predicate: Callable[[Position], bool], timeout: float = DELIVERY_TIMEOUT_SECONDS) -> Position:
        """Polls the API until one position matches the predicate, or fails after the timeout."""
        deadline = time.monotonic() + timeout
        with httpx.Client(timeout=ENVIRONMENT_CHECK_TIMEOUT_SECONDS) as client:
            while True:
                response = client.get(POSITIONS_URL)
                response.raise_for_status()
                matching = [position for position in response.json() if predicate(position)]
                if matching:
                    return matching[0]
                if time.monotonic() >= deadline:
                    pytest.fail(f"No matching position in GET {POSITIONS_URL} after {timeout:.0f} s")
                time.sleep(0.2)


@pytest.fixture(scope="session")
def positions_api() -> PositionsApi:
    return PositionsApi()


# --- SSE stream -------------------------------------------------------------


class PositionStream:
    """Listens to the SSE stream in a background thread, so that tests can wait for a position with a deadline."""

    def __init__(self) -> None:
        self._client = httpx.Client(timeout=httpx.Timeout(ENVIRONMENT_CHECK_TIMEOUT_SECONDS, read=None))
        self._positions: queue.Queue[Position] = queue.Queue()
        self._opened = threading.Event()
        self._closing = threading.Event()
        self._error: BaseException | None = None
        self._thread = threading.Thread(target=self._listen, name="sse-listener", daemon=True)

    def __enter__(self) -> Self:
        self._thread.start()
        # Waits for the response headers: from then on, the backend sends every new position to this stream.
        if not self._opened.wait(ENVIRONMENT_CHECK_TIMEOUT_SECONDS) or self._error:
            pytest.fail(f"Could not open the SSE stream {STREAM_URL}: {self._error or 'timeout'}")
        return self

    def __exit__(self, *_) -> None:
        self._closing.set()
        self._client.close()  # Interrupts the blocked read of the listener thread.
        self._thread.join(ENVIRONMENT_CHECK_TIMEOUT_SECONDS)

    def _listen(self) -> None:
        try:
            with connect_sse(self._client, "GET", STREAM_URL) as source:
                source.response.raise_for_status()
                self._opened.set()
                for event in source.iter_sse():
                    if event.event == "positions":
                        for position in event.json():
                            self._positions.put(position)
        except Exception as error:  # noqa: BLE001 — any error is reported to the test, unless the stream is closing.
            if not self._closing.is_set():
                self._error = error
        finally:
            self._opened.set()

    def wait_for(
        self, predicate: Callable[[Position], bool], count: int = 1, timeout: float = DELIVERY_TIMEOUT_SECONDS
    ) -> list[Position]:
        """Returns the first `count` positions matching the predicate, or fails after the timeout."""
        deadline = time.monotonic() + timeout
        matching: list[Position] = []
        while len(matching) < count:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or self._error:
                pytest.fail(
                    f"{len(matching)}/{count} matching position(s) in the SSE stream after {timeout:.0f} s"
                    + (f" (stream error: {self._error})" if self._error else "")
                )
            try:
                position = self._positions.get(timeout=min(remaining, 0.5))
            except queue.Empty:
                continue
            if predicate(position):
                matching.append(position)
        return matching


@pytest.fixture
def position_stream() -> Iterator[PositionStream]:
    """The SSE stream, already open: positions published afterwards are received."""
    with PositionStream() as stream:
        yield stream
