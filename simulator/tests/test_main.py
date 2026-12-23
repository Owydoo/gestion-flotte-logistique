import pytest

from simulator.main import parse_args


def test_defaults_simulate_truck_001_to_020_with_a_fixed_seed():
    args = parse_args([])

    assert args.fleet_size == 20
    assert args.id_prefix == "truck"
    assert args.seed == 42
    assert args.driving_interval == 1.0
    assert args.parked_interval == 10.0
    assert args.bootstrap_servers == "localhost:9092"


def test_options_are_read():
    """A small fleet with its own prefix runs next to `just up`, e.g. in the end-to-end smoke test."""
    args = parse_args(
        [
            "--fleet-size",
            "3",
            "--id-prefix",
            "e2e-smoke",
            "--seed",
            "7",
            "--driving-interval",
            "0.5",
            "--parked-interval",
            "1",
            "--bootstrap-servers",
            "kafka:29092",
        ]
    )

    assert (args.fleet_size, args.id_prefix, args.seed) == (3, "e2e-smoke", 7)
    assert (args.driving_interval, args.parked_interval) == (0.5, 1.0)
    assert args.bootstrap_servers == "kafka:29092"


@pytest.mark.parametrize("removed", ["--truck-id", "--speed", "--interval"])
def test_former_options_are_gone(removed):
    with pytest.raises(SystemExit):
        parse_args([removed, "1"])


@pytest.mark.parametrize("invalid", [["--fleet-size", "0"], ["--parked-interval", "0"]])
def test_rejects_invalid_values(invalid):
    with pytest.raises(SystemExit):
        parse_args(invalid)
