import pytest

from simulator.routes import (
    GRENOBLE,
    LYON,
    City,
    GeoPoint,
    RoundTrip,
    StraightLineRoute,
    StraightLineRouteCalculator,
    distance_km,
)

ORIGIN = GeoPoint(45.0, 5.0)
DESTINATION = GeoPoint(46.0, 5.0)  # Due north, about 111.2 km away.


def test_distance_between_lyon_and_grenoble():
    assert distance_km(LYON.location, GRENOBLE.location) == pytest.approx(94.8, abs=1.0)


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
    route = StraightLineRouteCalculator().route(LYON, GRENOBLE)

    assert route.point_at(0) == LYON.location
    assert route.point_at(route.length_km) == GRENOBLE.location


class TestRoundTrip:
    # 111.2 km at 111.2 km/h: one hour per leg.
    route = StraightLineRoute(ORIGIN, DESTINATION)
    trip = RoundTrip(route, speed_kmh=route.length_km)

    def test_starts_at_the_origin(self):
        assert self.trip.position_after(0) == ORIGIN

    def test_half_way_after_half_an_hour(self):
        assert self.trip.position_after(1800).latitude == pytest.approx(45.5)

    def test_reaches_the_destination_after_one_hour(self):
        assert self.trip.position_after(3600).latitude == pytest.approx(46.0)

    def test_drives_back_towards_the_origin(self):
        assert self.trip.position_after(3600 + 900).latitude == pytest.approx(45.75)

    def test_loops_after_a_full_round_trip(self):
        assert self.trip.position_after(2 * 3600 + 1800).latitude == pytest.approx(45.5)

    def test_moves_about_19_metres_per_second_at_70_kmh(self):
        trip = RoundTrip(StraightLineRouteCalculator().route(LYON, GRENOBLE), speed_kmh=70)

        step_km = distance_km(trip.position_after(10), trip.position_after(11))

        assert step_km == pytest.approx(70 / 3600, rel=0.01)


def test_round_trip_on_an_empty_route_stays_put():
    here = City("Ici", ORIGIN)
    trip = RoundTrip(StraightLineRouteCalculator().route(here, here), speed_kmh=70)

    assert trip.position_after(120) == ORIGIN
