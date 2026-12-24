import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest

from simulator.behaviour import DRIVING_SPEED_KMH, PARKED_MAX, PARKED_MIN, Parked, TruckState, Wandering
from simulator.cities import load_cities
from simulator.geo import GeoPoint, distance_km
from simulator.routes import StraightLineRouteCalculator

CITIES = load_cities()
CALCULATOR = StraightLineRouteCalculator()
START = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)
LYON = CITIES.named("Lyon")
MINUTE = timedelta(minutes=1)
SECOND = timedelta(seconds=1)


def parked(seed=1, city=LYON):
    return Wandering.parked(city, START, CITIES, CALCULATOR, random.Random(seed))


def on_the_road(seed=1, city=LYON):
    return Wandering.on_the_road(city, START, CITIES, CALCULATOR, random.Random(seed))


def city_at(location):
    return next(city for city in CITIES if city.location == location)


def walk(behaviour, until, step=SECOND, start=START):
    """(time, state) every `step` from `start` to `until`, as the main loop would ask."""
    samples = []
    now = start
    while now <= until:
        samples.append((now, behaviour.state_at(now)))
        now += step
    return samples


@dataclass
class Leg:
    """A run of samples with the same driving flag: a stop in a city, or a trip."""

    driving: bool
    start: datetime
    end: datetime  # First sample of the next leg, or the last sample.
    positions: list[GeoPoint]


def legs(samples):
    """Splits a forward walk into stops and trips."""
    result: list[Leg] = []
    for now, state in samples:
        if result and result[-1].driving == state.driving:
            result[-1].positions.append(state.position)
            result[-1].end = now
            continue
        if result:
            result[-1].end = now
        result.append(Leg(state.driving, now, now, [state.position]))
    return result


def on_segment(point, a, b, tolerance_km=0.5):
    """A point is on the straight route from a to b when going through it does not make the trip longer."""
    return distance_km(a, point) + distance_km(point, b) == pytest.approx(distance_km(a, b), abs=tolerance_km)


def test_parked_truck_stays_forever_in_its_city():
    assert Parked(LYON).state_at(START + timedelta(days=3)) == TruckState(LYON.location, driving=False)


@pytest.mark.parametrize("seed", range(20))
def test_a_parked_start_leaves_within_two_hours(seed):
    first = legs(walk(parked(seed), START + PARKED_MAX + timedelta(hours=6), MINUTE))[0]

    assert not first.driving
    assert set(first.positions) == {LYON.location}
    assert first.end - START <= PARKED_MAX + MINUTE


@pytest.mark.parametrize("seed", range(20))
def test_an_on_the_road_start_is_on_a_route_to_a_neighbour(seed):
    first, stop = legs(walk(on_the_road(seed), START + timedelta(hours=6), SECOND))[:2]

    assert first.driving
    destination = city_at(stop.positions[0])
    assert destination in CITIES.neighbours(LYON)
    assert all(on_segment(point, LYON.location, destination.location) for point in first.positions)


@pytest.mark.parametrize("seed", range(20))
def test_a_full_cycle(seed):
    """Parked between 30 min and 2 h, then drives to a neighbour in length / 70 km/h, then parks there."""
    _, trip, stop, _ = legs(walk(parked(seed), START + timedelta(hours=12), SECOND))[:4]
    destination = city_at(stop.positions[0])

    assert trip.driving
    assert not stop.driving
    assert destination in CITIES.neighbours(LYON)
    assert all(on_segment(point, LYON.location, destination.location) for point in trip.positions)
    expected = timedelta(hours=distance_km(LYON.location, destination.location) / DRIVING_SPEED_KMH)
    assert abs((trip.end - trip.start) - expected) <= 2 * SECOND
    assert set(stop.positions) == {destination.location}
    assert PARKED_MIN - SECOND <= stop.end - stop.start <= PARKED_MAX + SECOND


def test_the_truck_moves_forward_at_70_kmh():
    truck = on_the_road(3)
    a = truck.state_at(START).position
    b = truck.state_at(START + timedelta(minutes=6)).position

    assert distance_km(a, b) == pytest.approx(7.0, abs=0.05)  # 70 km/h for 6 min.


def test_same_seed_same_positions():
    until = START + timedelta(hours=12)

    assert walk(on_the_road(5), until, MINUTE) == walk(on_the_road(5), until, MINUTE)
    assert walk(parked(5), until, MINUTE) == walk(parked(5), until, MINUTE)


def test_different_seeds_different_positions():
    until = START + timedelta(hours=12)

    assert walk(on_the_road(5), until, MINUTE) != walk(on_the_road(6), until, MINUTE)


def test_sparse_queries_give_the_same_positions_as_dense_ones():
    """Steps are drawn lazily, but the draws do not depend on how often the state is asked."""
    until = START + timedelta(hours=24)
    dense = dict(walk(on_the_road(8), until, MINUTE))
    sparse = walk(on_the_road(8), until, timedelta(minutes=37))

    assert all(dense[now] == state for now, state in sparse)


@pytest.mark.parametrize("start", [parked, on_the_road])
def test_over_two_days_the_truck_only_parks_in_cities_and_drives_between_neighbours(start):
    samples = walk(start(11), START + timedelta(hours=48), MINUTE)
    locations = {city.location for city in CITIES}

    trips = 0
    origin = LYON
    leg: list = []
    for _, state in samples:
        if state.driving:
            leg.append(state.position)
            continue
        assert state.position in locations
        if leg:
            destination = city_at(state.position)
            assert destination in CITIES.neighbours(origin)
            assert all(on_segment(point, origin.location, destination.location) for point in leg)
            trips += 1
            leg = []
        origin = city_at(state.position)

    assert trips >= 8  # At most 2 h parked and a few hours driving: many cycles in two days.
