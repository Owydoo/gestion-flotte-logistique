import random
from datetime import UTC, datetime, timedelta

import pytest

from simulator.behaviour import Wandering
from simulator.cities import load_cities
from simulator.clock import (
    FOLLOWED,
    FOLLOWED_NEW,
    NEW,
    RESUMED,
    ClockReference,
    SimulationClock,
    new_reference,
    resume,
    start_clock,
)
from simulator.routes import StraightLineRouteCalculator

START = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)
REAL_START = datetime(2026, 12, 23, 9, 30, tzinfo=UTC)


class FakeWallTime:
    """A wall clock (UTC) that only moves when the test says so."""

    def __init__(self, start: datetime = REAL_START) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now += timedelta(**delta)


class InMemoryClockStore:
    """A fake of the clock topic: keeps the published reference points in memory."""

    def __init__(self, reference: ClockReference | None = None) -> None:
        self.published: list[ClockReference] = [reference] if reference else []
        self.saved: list[ClockReference] = []

    def load(self) -> ClockReference | None:
        return self.published[-1] if self.published else None

    def save(self, reference: ClockReference) -> None:
        self.published.append(reference)
        self.saved.append(reference)


def reference(speed: float = 10.0) -> ClockReference:
    return ClockReference(simulated_time=START, real_time=REAL_START, speed=speed)


# --- Reference point --------------------------------------------------------


def test_the_reference_point_gives_its_simulated_time_at_its_real_instant():
    assert reference().simulated_at(REAL_START) == START


def test_the_simulated_time_runs_speed_times_as_fast_as_the_real_time():
    assert reference(speed=1).simulated_at(REAL_START + timedelta(seconds=90)) == START + timedelta(seconds=90)
    assert reference(speed=10).simulated_at(REAL_START + timedelta(seconds=1)) == START + timedelta(seconds=10)
    assert reference(speed=10).simulated_at(REAL_START + timedelta(minutes=6)) == START + timedelta(hours=1)


def test_a_reference_point_at_speed_0_is_a_pause():
    paused = reference(speed=0)

    assert paused.simulated_at(REAL_START + timedelta(hours=5)) == START


def test_a_real_instant_before_the_reference_one_does_not_go_back():
    assert reference().simulated_at(REAL_START - timedelta(hours=1)) == START


@pytest.mark.parametrize("speed", [-1, float("nan"), float("inf")])
def test_rejects_a_speed_that_is_negative_or_not_finite(speed):
    with pytest.raises(ValueError):
        reference(speed=speed)


def test_rejects_naive_times():
    with pytest.raises(ValueError):
        ClockReference(simulated_time=START.replace(tzinfo=None), real_time=REAL_START, speed=1)


# --- Resuming at start-up ---------------------------------------------------


def test_without_a_previous_reference_a_new_clock_starts_at_the_current_real_time():
    assert resume(None, REAL_START, speed=10) == ClockReference(REAL_START, REAL_START, 10)


def test_resumes_at_factor_10_after_1_hour_stopped_10_hours_later():
    restart = REAL_START + timedelta(hours=1)

    resumed = resume(reference(speed=10), restart, speed=10)

    assert resumed == ClockReference(simulated_time=START + timedelta(hours=10), real_time=restart, speed=10)


def test_a_change_of_factor_makes_no_jump():
    restart = REAL_START + timedelta(minutes=6)  # One simulated hour later, at x10.

    resumed = resume(reference(speed=10), restart, speed=1)

    assert resumed.simulated_at(restart) == START + timedelta(hours=1)
    assert resumed.simulated_at(restart + timedelta(minutes=6)) == START + timedelta(hours=1, minutes=6)


def test_resumes_a_paused_clock_where_it_was_paused():
    restart = REAL_START + timedelta(hours=3)

    resumed = resume(reference(speed=0), restart, speed=10)

    assert resumed == ClockReference(simulated_time=START, real_time=restart, speed=10)


def test_the_simulated_time_never_goes_back_from_one_start_to_the_next():
    store = InMemoryClockStore()
    wall_time = FakeWallTime()
    simulated_times = []
    # Starts and stops, with changes of factor, a crash (no clean stop) and a wall clock set back.
    for real_seconds, speed in [(0, 10), (60, 1), (3600, 10), (-600, 10), (5, 0.5), (0, 20)]:
        wall_time.advance(seconds=real_seconds)
        started, _ = start_clock(store, speed=speed, follow=False, wall_time=wall_time)
        simulated_times.append(started.simulated_time)

    assert simulated_times == sorted(simulated_times)
    assert simulated_times[-1] > simulated_times[0]


# --- Start-up: publishing or following --------------------------------------


def test_starts_a_new_clock_and_publishes_it_when_the_topic_is_empty():
    store = InMemoryClockStore()

    started, origin = start_clock(store, speed=10, follow=False, wall_time=FakeWallTime())

    assert origin == NEW
    assert started == new_reference(REAL_START, 10)
    assert store.saved == [started]


def test_resumes_the_clock_of_the_topic_and_publishes_the_new_reference_point():
    store = InMemoryClockStore(reference(speed=10))
    wall_time = FakeWallTime(REAL_START + timedelta(hours=1))

    started, origin = start_clock(store, speed=10, follow=False, wall_time=wall_time)

    assert origin == RESUMED
    assert started == ClockReference(START + timedelta(hours=10), REAL_START + timedelta(hours=1), 10)
    assert store.saved == [started]


def test_following_runs_on_the_clock_of_the_topic_at_its_speed_without_publishing():
    store = InMemoryClockStore(reference(speed=10))

    started, origin = start_clock(store, speed=1, follow=True, wall_time=FakeWallTime())

    assert origin == FOLLOWED
    assert started == reference(speed=10)
    assert store.saved == []


def test_following_an_empty_topic_starts_a_clock_of_its_own_without_publishing():
    store = InMemoryClockStore()

    started, origin = start_clock(store, speed=3, follow=True, wall_time=FakeWallTime())

    assert origin == FOLLOWED_NEW
    assert started == new_reference(REAL_START, 3)
    assert store.saved == []


# --- Running clock ----------------------------------------------------------


def test_the_running_clock_follows_the_wall_clock_from_the_reference_point():
    wall_time = FakeWallTime(REAL_START + timedelta(hours=1))
    clock = SimulationClock(reference(speed=10), wall_time=wall_time)

    assert clock.speed == 10
    assert clock.now() == START + timedelta(hours=10)
    wall_time.advance(seconds=1)
    assert clock.now() == START + timedelta(hours=10, seconds=10)


def test_the_running_clock_never_goes_back_when_the_wall_clock_is_set_back():
    wall_time = FakeWallTime()
    clock = SimulationClock(reference(speed=10), wall_time=wall_time)
    wall_time.advance(minutes=1)
    before = clock.now()

    wall_time.advance(seconds=-30)

    assert clock.now() == before


def test_defaults_to_the_real_wall_clock():
    before = datetime.now(UTC)
    clock = SimulationClock(new_reference(before, speed=1))

    assert before <= clock.now() <= datetime.now(UTC)


def real_seconds_to_arrival(speed: float) -> float:
    """Real seconds a truck on the road needs to reach its destination, its behaviour following the clock."""
    cities = load_cities()
    wall_time = FakeWallTime()
    clock = SimulationClock(ClockReference(START, REAL_START, speed), wall_time=wall_time)
    truck = Wandering.on_the_road(
        cities.named("Lyon"), clock.now(), cities, StraightLineRouteCalculator(), random.Random(3)
    )
    assert truck.state_at(clock.now()).driving
    elapsed = 0.0
    while truck.state_at(clock.now()).driving:
        wall_time.advance(seconds=1)
        elapsed += 1
    return elapsed


def test_a_trip_ends_ten_times_sooner_at_factor_10():
    at_real_speed = real_seconds_to_arrival(speed=1)
    accelerated = real_seconds_to_arrival(speed=10)

    assert at_real_speed > 600  # A trip of several minutes at least, so that the ratio is meaningful.
    assert accelerated == pytest.approx(at_real_speed / 10, abs=1)
