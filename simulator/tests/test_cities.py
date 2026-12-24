import pytest

from simulator.cities import NEIGHBOUR_MAX_KM, Cities, City, load_cities
from simulator.geo import GeoPoint, distance_km

CITIES = load_cities()
CITY_LIST = list(CITIES)


def test_loads_about_forty_cities():
    assert 35 <= len(CITIES) <= 45


@pytest.mark.parametrize("city", CITY_LIST, ids=lambda city: city.name)
def test_cities_are_in_metropolitan_france(city):
    assert 41.0 <= city.location.latitude <= 51.5
    assert -5.5 <= city.location.longitude <= 10.0


def test_names_are_unique():
    names = [city.name for city in CITIES]

    assert len(set(names)) == len(names)


@pytest.mark.parametrize("city", CITY_LIST, ids=lambda city: city.name)
def test_each_city_has_at_least_three_neighbours_within_300_km(city):
    neighbours = CITIES.neighbours(city)

    assert len(neighbours) >= 3
    assert all(distance_km(city.location, other.location) < NEIGHBOUR_MAX_KM for other in neighbours)
    assert city not in neighbours


def test_neighbourhood_is_symmetric():
    for city in CITIES:
        for neighbour in CITIES.neighbours(city):
            assert city in CITIES.neighbours(neighbour), f"{city.name} -> {neighbour.name}"


def test_finds_a_city_by_name():
    assert CITIES.named("Paris").name == "Paris"
    with pytest.raises(KeyError):
        CITIES.named("Atlantis")


def test_rejects_duplicate_names():
    with pytest.raises(ValueError):
        Cities([City("Ici", GeoPoint(45.0, 5.0)), City("Ici", GeoPoint(46.0, 5.0))])
