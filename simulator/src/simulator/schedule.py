"""When each truck publishes its position, in real time (decision 16: every second when driving, every 10 s parked).

Times are monotonic seconds (`time.monotonic()`), passed in by the caller: the schedule never reads the clock,
so that it is tested without waiting.
"""

from collections.abc import Callable, Sequence

DEFAULT_DRIVING_INTERVAL_SECONDS = 1.0
DEFAULT_PARKED_INTERVAL_SECONDS = 10.0


class PublishSchedule:
    """Tells which trucks are due to publish, and when the next one will be.

    The first publications are spread over the first driving interval, so that every truck appears at once on the map
    without a burst of messages. Each truck then publishes one interval after its previous *planned* publication
    (not the actual one), so that small delays do not add up; after a delay of more than one interval, the truck
    starts again from now rather than catching up with a burst.
    """

    def __init__(
        self,
        truck_ids: Sequence[str],
        start: float,
        driving_interval: float = DEFAULT_DRIVING_INTERVAL_SECONDS,
        parked_interval: float = DEFAULT_PARKED_INTERVAL_SECONDS,
    ) -> None:
        if driving_interval <= 0 or parked_interval <= 0:
            raise ValueError("Intervals must be positive")
        self._driving_interval = driving_interval
        self._parked_interval = parked_interval
        count = len(truck_ids)
        # First publication of each truck, staggered over the first driving interval, whatever its state.
        self._first = {truck_id: start + rank * driving_interval / count for rank, truck_id in enumerate(truck_ids)}
        # Last planned publication of each truck, once it has published.
        self._last: dict[str, float] = {}

    def _interval(self, driving: bool) -> float:
        return self._driving_interval if driving else self._parked_interval

    def _due_at(self, truck_id: str, driving: Callable[[str], bool]) -> float:
        last = self._last.get(truck_id)
        return self._first[truck_id] if last is None else last + self._interval(driving(truck_id))

    def due(self, now: float, driving: Callable[[str], bool]) -> list[str]:
        """The trucks that must publish at `now`, in rank order; they are recorded as published."""
        due = []
        for truck_id in self._first:
            due_at = self._due_at(truck_id, driving)
            if now < due_at:
                continue
            due.append(truck_id)
            # More than one interval late: start again from now rather than catching up with a burst.
            late = now - due_at >= self._interval(driving(truck_id))
            self._last[truck_id] = now if late else due_at
        return due

    def next_due(self, driving: Callable[[str], bool]) -> float:
        """The next time a truck will be due (in the past if a truck is late); infinite for an empty fleet."""
        return min((self._due_at(truck_id, driving) for truck_id in self._first), default=float("inf"))
