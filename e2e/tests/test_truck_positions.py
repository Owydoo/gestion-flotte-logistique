"""Scenarios: the test plays the simulator and publishes TruckPositionReported messages itself.

Each test uses its own truck, in its own city, so that the trucks it leaves in the database can be told apart on the map.
"""

import pytest

PARIS = (48.8566, 2.3522)
GRENOBLE = (45.1885, 5.7245)


def test_rest_api_returns_the_position_of_a_new_truck(publisher, positions_api, truck_id, narrate):
    latitude, longitude = PARIS
    publisher.publish(truck_id, latitude=latitude, longitude=longitude)
    narrate(f"Published a position of {truck_id} in Paris to Kafka")

    position = positions_api.wait_for(lambda position: position["truckId"] == truck_id)
    narrate("GET /api/tracking/positions returned it")

    assert position["latitude"] == pytest.approx(latitude)
    assert position["longitude"] == pytest.approx(longitude)


def test_sse_stream_pushes_a_reported_position(publisher, position_stream, truck_id, narrate):
    narrate("Opened the SSE stream /api/tracking/positions/stream")
    latitude, longitude = GRENOBLE
    message = publisher.publish(truck_id, latitude=latitude, longitude=longitude)
    narrate(f"Published a position of {truck_id} in Grenoble to Kafka")

    [position] = position_stream.wait_for(lambda position: position["truckId"] == truck_id)
    narrate("The SSE stream pushed it")

    assert position["latitude"] == pytest.approx(latitude)
    assert position["longitude"] == pytest.approx(longitude)
    assert position["reportedAt"].startswith(message.simulated_time.strftime("%Y-%m-%dT%H:%M:%S"))
