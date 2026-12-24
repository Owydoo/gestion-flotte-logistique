"""Generates the simulated fleet, deterministically from a seed."""

import random
from dataclasses import dataclass
from datetime import datetime

from simulator.behaviour import TruckBehaviour, TruckState, Wandering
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
    """A fleet of `size` trucks that drive at random between neighbouring cities (`Wandering`).

    Home cities are drawn without replacement: the list is shuffled once from the seed, and the truck of rank r takes
    the r-th city of the shuffled list (cycling when the fleet is larger than the list). Trucks thus start from
    distinct cities, and changing the fleet size keeps the first trucks as they were. At `start`, trucks of odd rank
    are already on the road from their home city, those of even rank parked in it: `(size + 1) // 2` trucks driving,
    whatever the size. Each truck has its own random generator, derived from the seed and its rank, for everything it
    draws: a truck does not depend on the others.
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
        rng = random.Random(f"{seed}/{rank}")
        begin = Wandering.on_the_road if rank % 2 == 1 else Wandering.parked
        fleet.append(SimulatedTruck(truck_id, begin(city, start, cities, route_calculator, rng)))
    return fleet
