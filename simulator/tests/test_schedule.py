import itertools

import pytest

from simulator.schedule import PublishSchedule

START = 1000.0  # Any monotonic time.
IDS = [f"t-{rank:03d}" for rank in range(1, 6)]


def parked(_truck_id: str) -> bool:
    return False


def driving(_truck_id: str) -> bool:
    return True


def run(schedule, until, step=0.05, state=parked):
    """Calls the schedule every `step` seconds until `until`, as the main loop would; returns (time, id) pairs."""
    publications = []
    for tick in range(round((until - START) / step) + 1):
        now = START + tick * step
        publications += [(now, truck_id) for truck_id in schedule.due(now, state)]
    return publications


def times_of(publications, truck_id):
    return [now for now, published in publications if published == truck_id]


def test_every_truck_publishes_within_the_first_driving_interval():
    publications = run(PublishSchedule(IDS, START), until=START + 0.99)

    assert sorted(truck_id for _, truck_id in publications) == IDS


def test_first_publications_are_staggered():
    schedule = PublishSchedule(IDS, START, driving_interval=1.0)

    firsts = [schedule.next_due(parked)]
    for _ in IDS:
        now = schedule.next_due(parked)
        assert len(schedule.due(now, parked)) == 1
        firsts.append(now)

    assert firsts[1:] == pytest.approx([START + rank * 0.2 for rank in range(5)])


def test_first_truck_publishes_at_once():
    assert PublishSchedule(IDS, START).due(START, parked) == [IDS[0]]


def test_parked_truck_publishes_every_10_seconds():
    publications = run(PublishSchedule(IDS, START), until=START + 60)

    times = times_of(publications, "t-003")
    gaps = [later - earlier for earlier, later in itertools.pairwise(times)]
    assert len(times) == 6
    assert gaps == pytest.approx([10.0] * 5, abs=0.06)


def test_driving_truck_publishes_every_second():
    publications = run(PublishSchedule(IDS, START), until=START + 10, state=driving)

    times = times_of(publications, "t-002")
    gaps = [later - earlier for earlier, later in itertools.pairwise(times)]
    assert len(times) == 10
    assert gaps == pytest.approx([1.0] * 9, abs=0.06)


def test_rhythm_follows_the_state_of_each_truck():
    publications = run(PublishSchedule(IDS, START), until=START + 20, state=lambda truck_id: truck_id == "t-001")

    assert len(times_of(publications, "t-001")) == 21
    assert len(times_of(publications, "t-005")) == 2


def run_changing(schedule, until, driving_from, driving_until, step=0.05):
    """Like `run`, for one truck driving between `driving_from` and `driving_until` (monotonic seconds)."""
    publications = []
    for tick in range(round((until - START) / step) + 1):
        now = START + tick * step
        is_driving = driving_from <= now < driving_until
        publications += [(now, truck_id) for truck_id in schedule.due(now, lambda _truck_id, d=is_driving: d)]
    return publications


def test_a_truck_setting_off_publishes_without_waiting_for_its_parked_interval():
    """Parked, then driving from START + 3.5: it publishes at once, then every second."""
    publications = run_changing(PublishSchedule(["t-001"], START), START + 8, START + 3.5, float("inf"))

    assert times_of(publications, "t-001") == pytest.approx(
        [START, START + 3.5, START + 4.5, START + 5.5, START + 6.5, START + 7.5]
    )


def test_a_truck_arriving_slows_down_to_its_parked_interval():
    """Driving, then parked from START + 3.5: the next publication comes 10 s after the last one on the road."""
    publications = run_changing(PublishSchedule(["t-001"], START), START + 30, START, START + 3.5)

    assert times_of(publications, "t-001") == pytest.approx(
        [START, START + 1, START + 2, START + 3, START + 13, START + 23]
    )


def test_no_drift_over_a_long_time():
    """A loop that always wakes up a little late does not shift the planned times."""
    schedule = PublishSchedule(["t-001"], START, parked_interval=10.0)
    times = []
    now = START
    for _ in range(1000):
        times += [now for _ in schedule.due(now, parked)]
        now = schedule.next_due(parked) + 0.03  # Always 30 ms late.

    assert len(times) == 1000
    assert times[-1] == pytest.approx(START + 999 * 10.0 + 0.03)


def test_no_burst_after_a_long_delay():
    schedule = PublishSchedule(["t-001"], START, driving_interval=1.0)
    schedule.due(START, driving)

    # The loop was stuck for a minute: one publication, then the normal rhythm from now on.
    assert schedule.due(START + 60.0, driving) == ["t-001"]
    assert schedule.due(START + 60.5, driving) == []
    assert schedule.next_due(driving) == pytest.approx(START + 61.0)


def test_next_due_tells_when_to_wake_up():
    schedule = PublishSchedule(["t-001", "t-002"], START, parked_interval=10.0)

    assert schedule.next_due(parked) == START
    schedule.due(START, parked)
    assert schedule.next_due(parked) == pytest.approx(START + 0.5)
    schedule.due(START + 0.5, parked)
    assert schedule.next_due(parked) == pytest.approx(START + 10.0)


def test_nothing_is_due_before_its_time():
    schedule = PublishSchedule(IDS, START)
    schedule.due(START + 1.0, parked)

    assert schedule.due(START + 5.0, parked) == []


def test_rejects_non_positive_intervals():
    with pytest.raises(ValueError):
        PublishSchedule(IDS, START, driving_interval=0)
