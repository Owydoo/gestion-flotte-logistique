"""The pure parts of the OSRM route fetcher; the real demo server is never called by the tests."""

import json

import pytest

from simulator.cities import Cities, City, load_cities
from simulator.geo import GeoPoint
from simulator.osrm import (
    USER_AGENT,
    fetch_routes,
    neighbour_pairs,
    read_entries,
    route_entry,
    route_url,
)

LYON = City("Lyon", GeoPoint(45.7578, 4.8320))
GRENOBLE = City("Grenoble", GeoPoint(45.1885, 5.7245))
VALENCE = City("Valence", GeoPoint(44.9334, 4.8924))
FAR_AWAY = City("Brest", GeoPoint(48.3904, -4.4861))
CITIES = Cities([LYON, GRENOBLE, VALENCE, FAR_AWAY])


def ok_response(distance_m=104_000.0, geometry="_p~iF~ps|U_ulLnnqC"):
    return {"code": "Ok", "routes": [{"distance": distance_m, "geometry": geometry}]}


def test_one_pair_per_couple_of_neighbours():
    pairs = [(a.name, b.name) for a, b in neighbour_pairs(CITIES)]

    assert pairs == [("Grenoble", "Lyon"), ("Grenoble", "Valence"), ("Lyon", "Valence")]


def test_the_real_cities_need_one_request_per_pair_of_neighbours():
    cities = load_cities()
    directed = sum(len(cities.neighbours(city)) for city in cities)

    assert len(neighbour_pairs(cities)) * 2 == directed


def test_url_gives_longitude_then_latitude():
    url = route_url(LYON, GRENOBLE)

    assert url.startswith("https://router.project-osrm.org/route/v1/driving/4.83200,45.75780;5.72450,45.18850?")
    assert "overview=simplified" in url and "geometries=polyline" in url


def test_user_agent_is_generic():
    assert USER_AGENT == "fleet-simulator-route-fetcher/1.0"


def test_entry_keeps_the_distance_and_the_polyline():
    assert route_entry(LYON, GRENOBLE, ok_response()) == {
        "from": "Lyon",
        "to": "Grenoble",
        "distanceKm": 104.0,
        "polyline": "_p~iF~ps|U_ulLnnqC",
    }


def test_entry_refuses_a_response_without_route():
    with pytest.raises(ValueError, match="Lyon to Grenoble"):
        route_entry(LYON, GRENOBLE, {"code": "NoRoute", "routes": []})


def test_fetches_the_missing_pairs_only_one_per_second_and_saves_them(tmp_path):
    path = tmp_path / "routes.json"
    calls, sleeps = [], []

    def fetch(url):
        calls.append(url)
        return ok_response()

    fetch_routes(path, CITIES, fetch=fetch, sleep=sleeps.append)
    assert len(calls) == 3 and sleeps == [1.0, 1.0, 1.0]
    assert set(read_entries(path)) == {("Grenoble", "Lyon"), ("Grenoble", "Valence"), ("Lyon", "Valence")}
    assert json.loads(path.read_text(encoding="utf-8"))["source"].startswith("OSRM")

    # A second run fetches nothing: the file is complete.
    calls.clear()
    fetch_routes(path, CITIES, fetch=fetch, sleep=sleeps.append)
    assert calls == []
