import re
from datetime import UTC, datetime

import pytest

from simulator.cities import load_cities
from simulator.fleet import generate_fleet, truck_ids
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


def test_each_truck_is_parked_in_a_city_of_the_list():
    locations = {city.location for city in CITIES}

    for truck in fleet(size=100):
        state = truck.state_at(START)
        assert not state.driving
        assert state.position in locations


def test_trucks_stay_parked_over_time():
    truck = fleet(size=1)[0]

    assert truck.state_at(START.replace(hour=18)) == truck.state_at(START)


def test_same_seed_same_fleet():
    assert snapshot(fleet(seed=7)) == snapshot(fleet(seed=7))


def test_different_seeds_different_fleets():
    assert snapshot(fleet(seed=1)) != snapshot(fleet(seed=2))


def test_a_truck_does_not_depend_on_the_fleet_size():
    assert snapshot(fleet(size=20)) == snapshot(fleet(size=50))[:20]


def test_trucks_park_in_distinct_cities_while_there_are_enough():
    positions = {truck.state_at(START).position for truck in fleet(size=len(CITIES))}

    assert len(positions) == len(CITIES)


def test_a_fleet_larger_than_the_city_list_cycles_over_it():
    positions = {truck.state_at(START).position for truck in fleet(size=len(CITIES) + 5)}

    assert len(positions) == len(CITIES)
