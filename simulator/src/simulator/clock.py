"""The simulated clock, internal to the simulator for now (not broadcast on Kafka yet).

It is defined by a reference point (a simulated time and the real instant it corresponds to) and an acceleration
factor: the simulated time runs `factor` times as fast as the real time from the reference point. This is the shape
of the future `HorlogeRéglée` event, which will broadcast it.
"""

import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

DEFAULT_TIME_FACTOR = 1.0


class SimulationClock:
    """Simulated time, `factor` times as fast as the real time.

    `real_time` gives real seconds (monotonic by default); it is injected so that tests never wait. The reference
    point is captured at creation: `simulated_start` (now by default) corresponds to the real instant `real_time()`.
    """

    def __init__(
        self,
        factor: float = DEFAULT_TIME_FACTOR,
        simulated_start: datetime | None = None,
        real_time: Callable[[], float] = time.monotonic,
    ) -> None:
        if not factor > 0:
            raise ValueError("The time factor must be positive")
        self._factor = factor
        self._real_time = real_time
        self._real_start = real_time()
        self._simulated_start = simulated_start if simulated_start is not None else datetime.now(UTC)

    @property
    def factor(self) -> float:
        return self._factor

    def now(self) -> datetime:
        """The current simulated time."""
        elapsed = self._real_time() - self._real_start
        return self._simulated_start + timedelta(seconds=elapsed * self._factor)
