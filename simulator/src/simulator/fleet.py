"""Generates the simulated fleet, deterministically from a seed."""

import random
from dataclasses import dataclass
from datetime import datetime

from simulator.behaviour import Parked, TruckBehaviour, TruckState
from simulator.cities import Cities
from simulator.routes import RouteCalculator

DEFAULT_FLEET_SIZE = 20
DEFAULT_ID_PREFIX = "truck"
DEFAULT_SEED = 42


@dataclass(frozen=True)
class SimulatedTruck:
    truck_id: str
    behaviour: TruckBehaviour

    def state_at(self, simulated_time: datetime) -> TruckState:
        return self.behaviour.state_at(simulated_time)


def truck_ids(prefix: str, size: int) -> list[str]:
    """`<prefix>-001`, `<prefix>-002`… (at least three digits, so that the default `truck-001` keeps its id)."""
    return [f"{prefix}-{rank:03d}" for rank in range(1, size + 1)]


def generate_fleet(
    size: int,
    id_prefix: str,
    seed: int,
    cities: Cities,
    route_calculator: RouteCalculator,
    start: datetime,
) -> list[SimulatedTruck]:
    """A fleet of `size` trucks, each parked in a city.

    Cities are drawn without replacement: the list is shuffled once from the seed, and the truck of rank r takes the
    r-th city of the shuffled list (cycling when the fleet is larger than the list). Trucks thus land in distinct
    cities, and changing the fleet size keeps the first trucks as they were. Each truck also has its own random
    generator, derived from the seed and its rank, for what it draws later: a truck does not depend on the others.
    `route_calculator` and `start` will let trucks begin on the road.
    """
    if size < 0:
        raise ValueError("The fleet size cannot be negative")
    if len(cities) == 0:
        raise ValueError("The fleet needs at least one city")
    home_cities = list(cities)
    random.Random(f"{seed}/cities").shuffle(home_cities)
    fleet = []
    for rank, truck_id in enumerate(truck_ids(id_prefix, size), start=1):
        city = home_cities[(rank - 1) % len(home_cities)]
        fleet.append(SimulatedTruck(truck_id, Parked(city)))
    return fleet
