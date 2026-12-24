"""The French cities where trucks park, load and deliver, and which of them are neighbours.

The list lives in a versioned data file (data/cities.json): name and coordinates of the city centre.
Two cities are neighbours when they are less than NEIGHBOUR_MAX_KM apart as the crow flies: trucks only
drive from a city to one of its neighbours, so that trips last a few hours at most.
"""

import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from importlib import resources

from simulator.geo import GeoPoint, distance_km

NEIGHBOUR_MAX_KM = 300.0


@dataclass(frozen=True)
class City:
    name: str
    location: GeoPoint


class Cities:
    """An immutable set of cities, with the neighbours of each one computed once."""

    def __init__(self, cities: Sequence[City], neighbour_max_km: float = NEIGHBOUR_MAX_KM) -> None:
        names = [city.name for city in cities]
        if len(set(names)) != len(names):
            raise ValueError("City names must be unique")
        self._cities = tuple(cities)
        self._neighbours = {
            city.name: tuple(
                other
                for other in self._cities
                if other != city and distance_km(city.location, other.location) < neighbour_max_km
            )
            for city in self._cities
        }

    def __iter__(self) -> Iterator[City]:
        return iter(self._cities)

    def __len__(self) -> int:
        return len(self._cities)

    def __getitem__(self, index: int) -> City:
        return self._cities[index]

    def named(self, name: str) -> City:
        for city in self._cities:
            if city.name == name:
                return city
        raise KeyError(name)

    def neighbours(self, city: City) -> tuple[City, ...]:
        """Cities less than the neighbour distance away from `city`, `city` excluded."""
        return self._neighbours[city.name]


def load_cities() -> Cities:
    """The cities of the simulation, read from the data file shipped with the package."""
    raw = json.loads(resources.files("simulator").joinpath("data", "cities.json").read_text(encoding="utf-8"))
    return Cities([City(item["name"], GeoPoint(item["latitude"], item["longitude"])) for item in raw])
