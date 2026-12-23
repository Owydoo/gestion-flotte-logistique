import random
from datetime import UTC, datetime, timedelta

import pytest

from simulator.behaviour import Wandering
from simulator.cities import load_cities
from simulator.clock import SimulationClock
from simulator.routes import StraightLineRouteCalculator

START = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)


class FakeRealTime:
    """Real seconds that only move when the test says so."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_reference_point_is_respected():
    real_time = FakeRealTime(start=12345.0)
    clock = SimulationClock(factor=10, simulated_start=START, real_time=real_time)

    assert clock.now() == START


def test_defaults_to_real_speed_from_now():
    before = datetime.now(UTC)
    clock = SimulationClock(real_time=FakeRealTime())

    assert clock.factor == 1.0
    assert before <= clock.now() <= datetime.now(UTC)


def test_factor_1_runs_as_real_time():
    real_time = FakeRealTime()
    clock = SimulationClock(factor=1, simulated_start=START, real_time=real_time)

    real_time.advance(90)

    assert clock.now() == START + timedelta(seconds=90)


def test_factor_10_runs_ten_times_as_fast():
    real_time = FakeRealTime()
    clock = SimulationClock(factor=10, simulated_start=START, real_time=real_time)

    real_time.advance(1)
    assert clock.now() == START + timedelta(seconds=10)
    real_time.advance(359)
    assert clock.now() == START + timedelta(hours=1)


@pytest.mark.parametrize("factor", [0, -1, float("nan")])
def test_rejects_a_factor_that_is_not_positive(factor):
    with pytest.raises(ValueError):
        SimulationClock(factor=factor, real_time=FakeRealTime())


def real_seconds_to_arrival(factor: float) -> float:
    """Real seconds a truck on the road needs to reach its destination, its behaviour following the clock."""
    cities = load_cities()
    real_time = FakeRealTime()
    clock = SimulationClock(factor=factor, simulated_start=START, real_time=real_time)
    truck = Wandering.on_the_road(
        cities.named("Lyon"), clock.now(), cities, StraightLineRouteCalculator(), random.Random(3)
    )
    assert truck.state_at(clock.now()).driving
    elapsed = 0.0
    while truck.state_at(clock.now()).driving:
        real_time.advance(1)
        elapsed += 1
    return elapsed


def test_a_trip_ends_ten_times_sooner_at_factor_10():
    at_real_speed = real_seconds_to_arrival(factor=1)
    accelerated = real_seconds_to_arrival(factor=10)

    assert at_real_speed > 600  # A trip of several minutes at least, so that the ratio is meaningful.
    assert accelerated == pytest.approx(at_real_speed / 10, abs=1)
