import json
from datetime import UTC, datetime, timedelta

import pytest

from simulator import main as main_module
from simulator.behaviour import Parked, TruckState
from simulator.cities import load_cities
from simulator.clock import ClockReference, SimulationClock
from simulator.fleet import SimulatedTruck
from simulator.main import ROAD_ROUTES, STRAIGHT_ROUTES, parse_args, publish_due, route_calculator_for
from simulator.road_routes import MissingRouteError, PrecomputedRouteCalculator
from simulator.routes import StraightLineRouteCalculator
from simulator.schedule import PublishSchedule

START = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)
LYON = load_cities().named("Lyon")


def test_defaults_simulate_truck_001_to_020_with_a_fixed_seed():
    args = parse_args([])

    assert args.fleet_size == 20
    assert args.id_prefix == "truck"
    assert args.seed == 42
    assert args.driving_interval == 1.0
    assert args.parked_interval == 10.0
    assert args.bootstrap_servers == "localhost:9092"


def test_options_are_read():
    """A small fleet with its own prefix runs next to `just up`, e.g. in the end-to-end smoke test."""
    args = parse_args(
        [
            "--fleet-size",
            "3",
            "--id-prefix",
            "e2e-smoke",
            "--seed",
            "7",
            "--driving-interval",
            "0.5",
            "--parked-interval",
            "1",
            "--bootstrap-servers",
            "kafka:29092",
        ]
    )

    assert (args.fleet_size, args.id_prefix, args.seed) == (3, "e2e-smoke", 7)
    assert (args.driving_interval, args.parked_interval) == (0.5, 1.0)
    assert args.bootstrap_servers == "kafka:29092"


@pytest.mark.parametrize("removed", ["--truck-id", "--speed", "--interval"])
def test_former_options_are_gone(removed):
    with pytest.raises(SystemExit):
        parse_args([removed, "1"])


@pytest.mark.parametrize("invalid", [["--fleet-size", "0"], ["--parked-interval", "0"]])
def test_rejects_invalid_values(invalid):
    with pytest.raises(SystemExit):
        parse_args(invalid)


def test_publishes_the_clock_to_the_clock_topic_by_default():
    args = parse_args([])

    assert (args.follow_clock, args.clock_topic) == (False, "clock")


def test_a_trial_fleet_follows_the_clock_or_isolates_its_own():
    args = parse_args(["--follow-clock", "--clock-topic", "e2e-clock-1"])

    assert (args.follow_clock, args.clock_topic) == (True, "e2e-clock-1")


def test_the_help_of_the_id_prefix_recommends_following_the_clock(capsys):
    with pytest.raises(SystemExit):
        parse_args(["--help"])

    help_text = " ".join(capsys.readouterr().out.split())
    assert "trial fleet next to `just up`, add --follow-clock" in help_text


def test_time_factor_defaults_to_real_time():
    assert parse_args([]).time_factor == 1.0


def test_time_factor_is_read():
    assert parse_args(["--time-factor", "10"]).time_factor == 10.0
    assert parse_args(["--time-factor", "0.5"]).time_factor == 0.5


@pytest.mark.parametrize("factor", ["0", "-2"])
def test_rejects_a_time_factor_that_is_not_positive(factor):
    with pytest.raises(SystemExit):
        parse_args(["--time-factor", factor])


class FakeRealTime:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def wall(self) -> datetime:
        """The same real time, as a wall clock."""
        return datetime(2026, 12, 23, 9, 0, tzinfo=UTC) + timedelta(seconds=self.now)


class RecordingProducer:
    """Records what would be sent to Kafka."""

    def __init__(self) -> None:
        self.messages: list[tuple[str, bytes, bytes]] = []

    def produce(self, topic: str, key: bytes, value: bytes) -> None:
        self.messages.append((topic, key, value))

    def poll(self, timeout: float) -> int:
        return 0


def test_published_messages_carry_the_simulated_time_of_the_clock():
    real_time = FakeRealTime()
    clock = SimulationClock(ClockReference(START, real_time.wall(), speed=10), wall_time=real_time.wall)
    fleet = {"truck-001": SimulatedTruck("truck-001", Parked(LYON))}
    schedule = PublishSchedule(list(fleet), start=real_time())
    producer = RecordingProducer()

    real_time.advance(60)  # Ten simulated minutes later.
    states, published = publish_due(producer, fleet, schedule, clock, now=real_time())

    assert published == 1
    assert states["truck-001"] == TruckState(position=LYON.location, driving=False)
    [(topic, key, value)] = producer.messages
    message = json.loads(value)
    assert (topic, key) == ("tracking.positions", b"truck-001")
    assert datetime.fromisoformat(message["simulatedTime"]) == START + timedelta(minutes=10)
    assert message["data"]["truckId"] == "truck-001"


def test_road_routes_by_default():
    assert parse_args([]).routes == ROAD_ROUTES


def test_straight_routes_can_be_chosen():
    assert isinstance(route_calculator_for(STRAIGHT_ROUTES, load_cities()), StraightLineRouteCalculator)


def test_refuses_to_start_when_a_pair_of_neighbours_has_no_road_route(monkeypatch):
    monkeypatch.setattr(main_module, "load_precomputed_routes", lambda: PrecomputedRouteCalculator({}))

    with pytest.raises(MissingRouteError, match="without a precomputed route"):
        route_calculator_for(ROAD_ROUTES, load_cities())
