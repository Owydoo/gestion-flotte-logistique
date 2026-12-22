"""Scenarios: the test plays the simulator and publishes TruckPositionReported messages itself."""

import pytest


def test_rest_api_returns_the_position_of_a_new_truck(publisher, positions_api, truck_id):
    publisher.publish(truck_id, latitude=45.7578, longitude=4.832)

    position = positions_api.wait_for(lambda position: position["truckId"] == truck_id)

    assert position["latitude"] == pytest.approx(45.7578)
    assert position["longitude"] == pytest.approx(4.832)


def test_sse_stream_pushes_a_reported_position(publisher, position_stream, truck_id):
    message = publisher.publish(truck_id, latitude=45.1885, longitude=5.7245)

    [position] = position_stream.wait_for(lambda position: position["truckId"] == truck_id)

    assert position["latitude"] == pytest.approx(45.1885)
    assert position["longitude"] == pytest.approx(5.7245)
    assert position["reportedAt"].startswith(message.simulated_time.strftime("%Y-%m-%dT%H:%M:%S"))
