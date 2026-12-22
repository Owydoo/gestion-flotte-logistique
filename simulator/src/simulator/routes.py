"""Routes between cities, hidden behind an interface.

For now a route is a straight line between two cities. Precomputed road routes
(encoded polylines, see docs/03-architecture.md) will implement the same
`Route` and `RouteCalculator` protocols, without changing the driving logic.
"""

import math
from dataclasses import dataclass
from typing import Protocol

EARTH_RADIUS_KM = 6371.0088


@dataclass(frozen=True)
class GeoPoint:
    latitude: float
    longitude: float


@dataclass(frozen=True)
class City:
    name: str
    location: GeoPoint


LYON = City("Lyon", GeoPoint(45.7578, 4.8320))  # Place Bellecour
GRENOBLE = City("Grenoble", GeoPoint(45.1885, 5.7245))  # Place Grenette


class Route(Protocol):
    """A path from an origin to a destination, measured in kilometres."""

    @property
    def length_km(self) -> float: ...

    def point_at(self, distance_km: float) -> GeoPoint:
        """Point reached after driving `distance_km` from the origin (clamped to the route)."""
        ...


class RouteCalculator(Protocol):
    def route(self, origin: City, destination: City) -> Route: ...


def distance_km(a: GeoPoint, b: GeoPoint) -> float:
    """Great-circle distance (haversine formula)."""
    lat1, lat2 = math.radians(a.latitude), math.radians(b.latitude)
    d_lat = lat2 - lat1
    d_lon = math.radians(b.longitude - a.longitude)
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


@dataclass(frozen=True)
class StraightLineRoute:
    """Straight segment; points are interpolated linearly, which is accurate enough over ~100 km."""

    start: GeoPoint
    end: GeoPoint

    @property
    def length_km(self) -> float:
        return distance_km(self.start, self.end)

    def point_at(self, distance_km: float) -> GeoPoint:
        length = self.length_km
        ratio = 0.0 if length == 0 else min(max(distance_km / length, 0.0), 1.0)
        return GeoPoint(
            latitude=self.start.latitude + (self.end.latitude - self.start.latitude) * ratio,
            longitude=self.start.longitude + (self.end.longitude - self.start.longitude) * ratio,
        )


class StraightLineRouteCalculator:
    def route(self, origin: City, destination: City) -> Route:
        return StraightLineRoute(origin.location, destination.location)


@dataclass(frozen=True)
class RoundTrip:
    """A truck driving back and forth along a route, endlessly, at constant speed."""

    route: Route
    speed_kmh: float

    def position_after(self, elapsed_seconds: float) -> GeoPoint:
        length = self.route.length_km
        if length == 0:
            return self.route.point_at(0.0)
        driven_km = self.speed_kmh * max(elapsed_seconds, 0.0) / 3600
        lap_km = driven_km % (2 * length)
        # First half of the lap: outbound; second half: way back.
        return self.route.point_at(lap_km if lap_km <= length else 2 * length - lap_km)
