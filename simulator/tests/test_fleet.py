import re
from datetime import UTC, datetime, timedelta

import pytest

from simulator.cities import load_cities
from simulator.fleet import generate_fleet, truck_ids
from simulator.geo import distance_km
from simulator.routes import StraightLineRouteCalculator

CITIES = load_cities()
START = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)


def fleet(size=20, id_prefix="truck", seed=42):
    return generate_fleet(
        size=size,
        id_prefix=id_prefix,
        seed=seed,
        cities=CITIES,
        route_calculator=StraightLineRouteCalculator(),
        start=START,
    )


def on_segment(point, a, b, tolerance_km=0.5):
    return distance_km(a, point) + distance_km(point, b) == pytest.approx(distance_km(a, b), abs=tolerance_km)


def snapshot(trucks):
    """What the map shows of a fleet at the start: id, position, driving."""
    return [(truck.truck_id, truck.state_at(START)) for truck in trucks]


def test_ids_have_at_least_three_digits():
    assert truck_ids("truck", 3) == ["truck-001", "truck-002", "truck-003"]
    assert truck_ids("t", 1000)[-1] == "t-1000"


@pytest.mark.parametrize("size", [1, 3, 20, 250])
def test_fleet_has_the_requested_size(size):
    assert len(fleet(size=size)) == size


def test_ids_follow_the_prefix_and_are_unique():
    ids = [truck.truck_id for truck in fleet(size=20, id_prefix="essai")]

    assert all(re.fullmatch(r"essai-\d{3}", truck_id) for truck_id in ids)
    assert len(set(ids)) == 20
    assert ids[0] == "essai-001"


def test_default_ids_keep_truck_001():
    assert fleet()[0].truck_id == "truck-001"


@pytest.mark.parametrize("size", [1, 2, 3, 20, 101])
def test_half_of_the_fleet_starts_on_the_road(size):
    trucks = fleet(size=size)
    driving = [truck.truck_id for truck in trucks if truck.state_at(START).driving]

    assert len(driving) == (size + 1) // 2
    assert driving == [truck.truck_id for rank, truck in enumerate(trucks, start=1) if rank % 2 == 1]


def test_parked_trucks_are_in_a_city_and_driving_ones_between_neighbours():
    locations = {city.location for city in CITIES}

    for truck in fleet(size=100):
        state = truck.state_at(START)
        if not state.driving:
            assert state.position in locations
            continue
        # Drive on until arrival: the truck was on the straight line between its origin and a neighbour.
        now = START
        positions = [state.position]
        while (state := truck.state_at(now := now + timedelta(minutes=1))).driving:
            positions.append(state.position)
        destination = next(city for city in CITIES if city.location == state.position)
        assert any(
            destination in CITIES.neighbours(origin)
            and all(on_segment(point, origin.location, destination.location) for point in positions)
            for origin in CITIES
        )


def test_trucks_move_over_time():
    trucks = fleet(size=20)
    later = START + timedelta(hours=3)

    assert [truck.state_at(START) for truck in trucks] != [truck.state_at(later) for truck in trucks]


def test_same_seed_same_fleet():
    assert snapshot(fleet(seed=7)) == snapshot(fleet(seed=7))


def test_different_seeds_different_fleets():
    assert snapshot(fleet(seed=1)) != snapshot(fleet(seed=2))


def test_a_truck_does_not_depend_on_the_fleet_size():
    assert snapshot(fleet(size=20)) == snapshot(fleet(size=50))[:20]


def test_parked_trucks_are_in_distinct_cities_while_there_are_enough():
    positions = [state.position for state in starting_states(fleet(size=len(CITIES))) if not state.driving]

    assert len(set(positions)) == len(positions)


def starting_states(trucks):
    return [truck.state_at(START) for truck in trucks]
