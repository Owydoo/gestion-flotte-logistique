"""Road routes precomputed once from OSRM (data/routes.json, see simulator.osrm), behind the RouteCalculator protocol.

A route is an encoded polyline (Google's algorithm, precision 5). Only one direction is stored per pair of neighbour
cities: the way back is the way there, reversed. The simulator refuses to start when a pair of neighbours has no
route, rather than falling back to a straight line that would cross mountains or the sea.
"""

import bisect
import json
from collections.abc import Sequence
from dataclasses import dataclass
from importlib import resources
from itertools import pairwise

from simulator.cities import Cities, City
from simulator.geo import GeoPoint, distance_km
from simulator.routes import Route


class MissingRouteError(Exception):
    """No precomputed route between two cities: run `just routes` and commit data/routes.json."""


def decode_polyline(encoded: str, precision: int = 5) -> list[GeoPoint]:
    """Decodes an encoded polyline into points (latitude, longitude)."""
    factor = 10**precision
    points: list[GeoPoint] = []
    index = latitude = longitude = 0
    while index < len(encoded):
        deltas = []
        for _ in range(2):
            shift = result = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            deltas.append(~(result >> 1) if result & 1 else result >> 1)
        latitude += deltas[0]
        longitude += deltas[1]
        points.append(GeoPoint(latitude / factor, longitude / factor))
    return points


@dataclass(frozen=True)
class PolylineRoute:
    """A route along a list of points; positions are interpolated linearly on each segment."""

    points: tuple[GeoPoint, ...]

    def __post_init__(self) -> None:
        if not self.points:
            raise ValueError("A route needs at least one point")
        cumulative = [0.0]
        for a, b in pairwise(self.points):
            cumulative.append(cumulative[-1] + distance_km(a, b))
        object.__setattr__(self, "_cumulative_km", tuple(cumulative))

    @classmethod
    def of(cls, points: Sequence[GeoPoint]) -> PolylineRoute:
        return cls(tuple(points))

    @property
    def length_km(self) -> float:
        return self._cumulative_km[-1]

    def point_at(self, distance_km: float) -> GeoPoint:
        cumulative = self._cumulative_km
        if distance_km <= 0 or len(self.points) == 1:
            return self.points[0]
        if distance_km >= cumulative[-1]:
            return self.points[-1]
        segment = bisect.bisect_right(cumulative, distance_km) - 1
        start, end = self.points[segment], self.points[segment + 1]
        length = cumulative[segment + 1] - cumulative[segment]
        ratio = 0.0 if length == 0 else (distance_km - cumulative[segment]) / length
        return GeoPoint(
            latitude=start.latitude + (end.latitude - start.latitude) * ratio,
            longitude=start.longitude + (end.longitude - start.longitude) * ratio,
        )

    def reversed(self) -> PolylineRoute:
        return PolylineRoute(tuple(reversed(self.points)))


class PrecomputedRouteCalculator:
    """Routes between cities, read from precomputed polylines keyed by (origin name, destination name)."""

    def __init__(self, polylines: dict[tuple[str, str], str]) -> None:
        self._routes = {pair: PolylineRoute.of(decode_polyline(encoded)) for pair, encoded in polylines.items()}

    def route(self, origin: City, destination: City) -> Route:
        if origin == destination:
            return PolylineRoute((origin.location,))
        if (route := self._routes.get((origin.name, destination.name))) is not None:
            return route
        if (route := self._routes.get((destination.name, origin.name))) is not None:
            return route.reversed()
        raise MissingRouteError(f"No precomputed route between {origin.name} and {destination.name}")

    def missing_neighbour_pairs(self, cities: Cities) -> list[tuple[str, str]]:
        """Pairs of neighbour cities with no route in either direction, sorted."""
        missing = {
            tuple(sorted((city.name, neighbour.name)))
            for city in cities
            for neighbour in cities.neighbours(city)
            if (city.name, neighbour.name) not in self._routes and (neighbour.name, city.name) not in self._routes
        }
        return sorted(missing)

    def check_covers(self, cities: Cities) -> None:
        """Fails, naming the pairs, when a pair of neighbour cities has no route."""
        if missing := self.missing_neighbour_pairs(cities):
            names = ", ".join(f"{a} – {b}" for a, b in missing[:5]) + (" …" if len(missing) > 5 else "")
            raise MissingRouteError(
                f"{len(missing)} pair(s) of neighbour cities without a precomputed route ({names}): "
                "run `just routes` and commit data/routes.json"
            )


def load_precomputed_routes() -> PrecomputedRouteCalculator:
    """The routes of data/routes.json, shipped with the package."""
    document = json.loads(resources.files("simulator").joinpath("data", "routes.json").read_text(encoding="utf-8"))
    return PrecomputedRouteCalculator({(entry["from"], entry["to"]): entry["polyline"] for entry in document["routes"]})
