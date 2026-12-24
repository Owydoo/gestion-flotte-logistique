import pytest

from simulator.cities import Cities, City, load_cities
from simulator.geo import GeoPoint, distance_km
from simulator.road_routes import (
    MissingRouteError,
    PolylineRoute,
    PrecomputedRouteCalculator,
    decode_polyline,
    load_precomputed_routes,
)

# The example of Google's polyline documentation.
GOOGLE_EXAMPLE = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
A, B, C = GeoPoint(45.0, 5.0), GeoPoint(46.0, 5.0), GeoPoint(46.0, 6.0)

LYON = City("Lyon", GeoPoint(45.7578, 4.8320))
GRENOBLE = City("Grenoble", GeoPoint(45.1885, 5.7245))
VALENCE = City("Valence", GeoPoint(44.9334, 4.8924))
CITIES = Cities([LYON, GRENOBLE, VALENCE])
LYON_GRENOBLE = "_p~iF~ps|U_ulLnnqC"  # Any valid polyline will do.


def test_decodes_the_google_example():
    assert decode_polyline(GOOGLE_EXAMPLE) == [
        GeoPoint(38.5, -120.2),
        GeoPoint(40.7, -120.95),
        GeoPoint(43.252, -126.453),
    ]


class TestPolylineRoute:
    route = PolylineRoute((A, B, C))

    def test_length_is_the_sum_of_the_segments(self):
        assert self.route.length_km == pytest.approx(distance_km(A, B) + distance_km(B, C))

    def test_point_at_follows_the_segments(self):
        assert self.route.point_at(0) == A
        assert self.route.point_at(distance_km(A, B) / 2).latitude == pytest.approx(45.5)
        assert self.route.point_at(distance_km(A, B)) == B
        assert self.route.point_at(distance_km(A, B) + distance_km(B, C) / 2).longitude == pytest.approx(5.5, abs=0.01)

    def test_point_at_is_clamped_to_the_ends(self):
        assert self.route.point_at(-1) == A
        assert self.route.point_at(10_000) == C

    def test_reversed_runs_the_other_way(self):
        back = self.route.reversed()

        assert back.point_at(0) == C
        assert back.point_at(back.length_km) == A
        assert back.length_km == pytest.approx(self.route.length_km)

    def test_a_single_point_route_stays_put(self):
        assert PolylineRoute((A,)).point_at(3) == A


class TestPrecomputedRouteCalculator:
    calculator = PrecomputedRouteCalculator({("Lyon", "Grenoble"): LYON_GRENOBLE})

    def test_returns_the_stored_direction(self):
        assert self.calculator.route(LYON, GRENOBLE).point_at(0) == decode_polyline(LYON_GRENOBLE)[0]

    def test_the_way_back_is_the_way_there_reversed(self):
        there = self.calculator.route(LYON, GRENOBLE)
        back = self.calculator.route(GRENOBLE, LYON)

        assert back.point_at(0) == there.point_at(there.length_km)
        assert back.length_km == pytest.approx(there.length_km)

    def test_refuses_a_pair_without_route(self):
        with pytest.raises(MissingRouteError, match="Lyon and Valence"):
            self.calculator.route(LYON, VALENCE)

    def test_names_the_missing_pairs_of_neighbours(self):
        assert self.calculator.missing_neighbour_pairs(CITIES) == [("Grenoble", "Valence"), ("Lyon", "Valence")]
        with pytest.raises(MissingRouteError, match="2 pair"):
            self.calculator.check_covers(CITIES)


def test_the_committed_routes_cover_every_pair_of_neighbours():
    """Fails when cities.json changed without `just routes`."""
    assert load_precomputed_routes().missing_neighbour_pairs(load_cities()) == []


def test_committed_routes_start_and_end_near_their_cities():
    cities = load_cities()
    routes = load_precomputed_routes()
    for city in cities:
        for neighbour in cities.neighbours(city):
            route = routes.route(city, neighbour)
            # OSRM snaps the city centres to the nearest road.
            assert distance_km(route.point_at(0), city.location) < 5, (city.name, neighbour.name)
            assert distance_km(route.point_at(route.length_km), neighbour.location) < 5, (city.name, neighbour.name)
