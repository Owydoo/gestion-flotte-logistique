"""The simulated clock, defined by a reference point that the simulator publishes to the `clock` topic (`ClockSet`).

A reference point is a simulated time, the real (wall clock, UTC) instant it corresponds to, and a speed:

    simulated time = reference simulated time + (real now − reference real time) × speed

The real instant is a wall clock time, not a monotonic one, so that another process (or the simulator, after a
restart) reads the reference point and computes the same simulated time. The simulated time therefore keeps running
while the simulator is stopped, and a restart resumes it where it would be by now: it never goes back.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

DEFAULT_TIME_FACTOR = 1.0

WallTime = Callable[[], datetime]


def wall_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class ClockReference:
    """A reference point of the simulated clock: the content of a `ClockSet` message.

    `speed` is in simulated seconds per real second: 1 runs as real time, 10 ten times as fast, 0 is a pause.
    """

    simulated_time: datetime
    real_time: datetime
    speed: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.speed) and self.speed >= 0):
            raise ValueError("The speed of the clock must be a finite number, zero or more")
        if self.simulated_time.tzinfo is None or self.real_time.tzinfo is None:
            raise ValueError("The times of a reference point must be timezone-aware")

    def simulated_at(self, real_now: datetime) -> datetime:
        """The simulated time at the real instant `real_now`.

        A real instant before the reference one (the wall clock was set back) gives the reference simulated time:
        the simulated time never goes back.
        """
        elapsed = max(timedelta(0), real_now - self.real_time)
        return self.simulated_time + elapsed * self.speed


def new_reference(real_now: datetime, speed: float) -> ClockReference:
    """A new clock, starting at the current real time."""
    return ClockReference(simulated_time=real_now, real_time=real_now, speed=speed)


def resume(previous: ClockReference | None, real_now: datetime, speed: float) -> ClockReference:
    """The reference point to publish at start-up: the clock read from the topic, carried on to `real_now`.

    The new reference starts at the simulated time the previous one gives now, so that a change of speed makes no
    jump. Without a previous reference, a new clock starts at the current real time.
    """
    if previous is None:
        return new_reference(real_now, speed)
    return ClockReference(simulated_time=previous.simulated_at(real_now), real_time=real_now, speed=speed)


class ClockStore(Protocol):
    """Where the reference point of the clock is kept: the `clock` topic, or a fake in tests."""

    def load(self) -> ClockReference | None:
        """The last published reference point, or None when there is none yet."""
        ...

    def save(self, reference: ClockReference) -> None:
        """Publishes a new reference point."""
        ...


# Where the simulated time of a starting simulator comes from, as written in its start-up log.
RESUMED = "resumed"
NEW = "new"
FOLLOWED = "followed"
FOLLOWED_NEW = "followed, none published yet"


def start_clock(
    store: ClockStore, speed: float, follow: bool, wall_time: WallTime = wall_now
) -> tuple[ClockReference, str]:
    """Reads the last reference point and returns the one to run on, with where it comes from.

    Publishing (the default): resumes the clock read, or starts a new one, at `speed`, and publishes the new
    reference point. Following (`follow`): runs on the reference point read, at its own speed, and never publishes;
    `speed` only serves when none has been published yet.
    """
    previous = store.load()
    real_now = wall_time()
    if follow:
        if previous is None:
            return new_reference(real_now, speed), FOLLOWED_NEW
        return previous, FOLLOWED
    reference = resume(previous, real_now, speed)
    store.save(reference)
    return reference, NEW if previous is None else RESUMED


class SimulationClock:
    """The current simulated time, computed from a reference point and the wall clock.

    `wall_time` gives the real time (UTC); it is injected so that tests never wait. The simulated time it returns
    never goes back, even when the wall clock is set back: truck behaviours require times that only move forward.
    """

    def __init__(self, reference: ClockReference, wall_time: WallTime = wall_now) -> None:
        self._reference = reference
        self._wall_time = wall_time
        self._last = reference.simulated_at(wall_time())

    @property
    def reference(self) -> ClockReference:
        return self._reference

    @property
    def speed(self) -> float:
        return self._reference.speed

    def now(self) -> datetime:
        """The current simulated time."""
        self._last = max(self._last, self._reference.simulated_at(self._wall_time()))
        return self._last
