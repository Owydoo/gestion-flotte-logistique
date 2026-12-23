"""What a truck does over simulated time, hidden behind an interface.

A behaviour tells, for a simulated time, where the truck is and whether it is driving. The main loop and the
publication only depend on this interface: "parked" today, "drives at random" next, then a driver carrying out
its missions, without changing the rest.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from simulator.cities import City
from simulator.geo import GeoPoint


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
