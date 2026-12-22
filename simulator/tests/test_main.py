from simulator.main import TRUCK_ID, parse_args


def test_simulates_truck_001_by_default():
    assert parse_args([]).truck_id == TRUCK_ID == "truck-001"


def test_truck_id_can_be_chosen():
    """Lets several simulators run side by side, e.g. the end-to-end smoke test next to `just up`."""
    assert parse_args(["--truck-id", "e2e-smoke"]).truck_id == "e2e-smoke"
