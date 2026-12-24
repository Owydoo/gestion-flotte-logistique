"""What a truck does over simulated time, hidden behind an interface.

A behaviour tells, for a simulated time, where the truck is and whether it is driving. The main loop and the
publication only depend on this interface: "drives at random" today (`Wandering`), then a driver carrying out its
missions, without changing the rest.
"""

import random
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Protocol

from simulator.cities import Cities, City
from simulator.geo import GeoPoint
from simulator.routes import Route, RouteCalculator

DRIVING_SPEED_KMH = 70.0
PARKED_MIN = timedelta(minutes=30)
PARKED_MAX = timedelta(hours=2)


@dataclass(frozen=True)
class TruckState:
    position: GeoPoint
    driving: bool


class TruckBehaviour(Protocol):
    def state_at(self, simulated_time: datetime) -> TruckState:
        """State of the truck at `simulated_time`. Successive calls never go back in time."""
        ...


@dataclass(frozen=True)
class Parked:
    """A truck parked in a city, for ever."""

    city: City

    def state_at(self, simulated_time: datetime) -> TruckState:
        return TruckState(position=self.city.location, driving=False)


@dataclass(frozen=True)
class _Stop:
    """Parked in `city` until `end`."""

    city: City
    end: datetime


@dataclass(frozen=True)
class _Trip:
    """Driving from `origin` to `destination` along `route`, from `departure` to `end`."""

    origin: City
    destination: City
    route: Route
    departure: datetime
    end: datetime


def _driving_time(route: Route) -> timedelta:
    return timedelta(hours=route.length_km / DRIVING_SPEED_KMH)


class Wandering:
    """A truck that drives at random between neighbouring cities.

    It parks in a city for a duration drawn uniformly between PARKED_MIN and PARKED_MAX, then drives in a straight
    line at DRIVING_SPEED_KMH to a neighbour drawn at random, parks there, and so on. Steps are drawn lazily, as
    `state_at` moves forward; all draws come from the truck's own random generator, so the same generator gives the
    same sequence of positions. A city without neighbours keeps the truck parked there.
    """

    def __init__(
        self, cities: Cities, route_calculator: RouteCalculator, rng: random.Random, first_step: _Stop | _Trip
    ) -> None:
        self._cities = cities
        self._route_calculator = route_calculator
        self._rng = rng
        self._step = first_step

    @classmethod
    def parked(
        cls, city: City, start: datetime, cities: Cities, route_calculator: RouteCalculator, rng: random.Random
    ) -> Wandering:
        """Starts parked in `city`, with a remaining time drawn uniformly between 0 and PARKED_MAX."""
        remaining = PARKED_MAX * rng.random()
        return cls(cities, route_calculator, rng, _Stop(city, start + remaining))

    @classmethod
    def on_the_road(
        cls, origin: City, start: datetime, cities: Cities, route_calculator: RouteCalculator, rng: random.Random
    ) -> Wandering:
        """Starts on the way from `origin` to a neighbour, at a point drawn uniformly along the route."""
        behaviour = cls(cities, route_calculator, rng, _Stop(origin, start))
        step = behaviour._trip_from(origin, start)
        if isinstance(step, _Trip):
            # A fictitious departure, so that the truck is at a uniformly drawn point of its route at `start`.
            elapsed = (step.end - step.departure) * rng.random()
            step = replace(step, departure=step.departure - elapsed, end=step.end - elapsed)
        behaviour._step = step
        return behaviour

    def _trip_from(self, city: City, departure: datetime) -> _Stop | _Trip:
        neighbours = self._cities.neighbours(city)
        if not neighbours:
            return self._stop_in(city, departure)
        destination = self._rng.choice(neighbours)
        route = self._route_calculator.route(city, destination)
        return _Trip(city, destination, route, departure, departure + _driving_time(route))

    def _stop_in(self, city: City, arrival: datetime) -> _Stop:
        duration = PARKED_MIN + (PARKED_MAX - PARKED_MIN) * self._rng.random()
        return _Stop(city, arrival + duration)

    def _next(self, step: _Stop | _Trip) -> _Stop | _Trip:
        if isinstance(step, _Stop):
            return self._trip_from(step.city, step.end)
        return self._stop_in(step.destination, step.end)

    def state_at(self, simulated_time: datetime) -> TruckState:
        while simulated_time >= self._step.end:
            self._step = self._next(self._step)
        step = self._step
        if isinstance(step, _Stop):
            return TruckState(position=step.city.location, driving=False)
        driven_km = (simulated_time - step.departure) / timedelta(hours=1) * DRIVING_SPEED_KMH
        return TruckState(position=step.route.point_at(driven_km), driving=True)
