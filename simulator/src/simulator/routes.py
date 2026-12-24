"""Routes between cities, hidden behind an interface.

For now a route is a straight line between two cities. Precomputed road routes
(encoded polylines, see docs/03-architecture.md) will implement the same
`Route` and `RouteCalculator` protocols, without changing the driving logic.
"""

from dataclasses import dataclass
from typing import Protocol

from simulator.cities import City
from simulator.geo import GeoPoint, distance_km


class Route(Protocol):
    """A path from an origin to a destination, measured in kilometres."""

    @property
    def length_km(self) -> float: ...

    def point_at(self, distance_km: float) -> GeoPoint:
        """Point reached after driving `distance_km` from the origin (clamped to the route)."""
        ...


class RouteCalculator(Protocol):
    def route(self, origin: City, destination: City) -> Route: ...


@dataclass(frozen=True)
class StraightLineRoute:
    """Straight segment; points are interpolated linearly, which is accurate enough over a few hundred km."""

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
