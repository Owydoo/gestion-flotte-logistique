import pytest

from simulator.cities import City
from simulator.geo import GeoPoint, distance_km
from simulator.routes import StraightLineRoute, StraightLineRouteCalculator

ORIGIN = GeoPoint(45.0, 5.0)
DESTINATION = GeoPoint(46.0, 5.0)  # Due north, about 111.2 km away.

SOUTH = City("Sud", ORIGIN)
NORTH = City("Nord", DESTINATION)


def test_distance_of_one_degree_of_latitude():
    assert distance_km(ORIGIN, DESTINATION) == pytest.approx(111.2, abs=0.1)


def test_straight_line_route_interpolates_between_its_ends():
    route = StraightLineRoute(ORIGIN, DESTINATION)

    assert route.length_km == pytest.approx(111.2, abs=0.1)
    assert route.point_at(0) == ORIGIN
    assert route.point_at(route.length_km / 4).latitude == pytest.approx(45.25)
    assert route.point_at(route.length_km) == DESTINATION


def test_straight_line_route_is_clamped_to_its_ends():
    route = StraightLineRoute(ORIGIN, DESTINATION)

    assert route.point_at(-5) == ORIGIN
    assert route.point_at(1000) == DESTINATION


def test_calculator_builds_a_route_between_two_cities():
    route = StraightLineRouteCalculator().route(SOUTH, NORTH)

    assert route.point_at(0) == SOUTH.location
    assert route.point_at(route.length_km) == NORTH.location


def test_route_within_a_city_has_no_length():
    route = StraightLineRouteCalculator().route(SOUTH, SOUTH)

    assert route.length_km == 0
    assert route.point_at(10) == ORIGIN
