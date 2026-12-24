"""Fetches the road routes between neighbour cities from the public OSRM demo server, once.

Run by hand (`just routes`, or `uv run python -m simulator.osrm` in simulator/); the result, data/routes.json, is
committed, so that the simulator never calls the network. The demo server is a free shared service: one request per
second at most, a generic User-Agent, and one request per pair of neighbours (the way back reuses the way there,
reversed). The run can be interrupted: pairs already in the file are not fetched again.

Each route keeps OSRM's "simplified" overview geometry, as an encoded polyline (precision 5): accurate enough for a
map of France, and small enough to commit.
"""

import json
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from pathlib import Path

from simulator.cities import Cities, City, load_cities

OSRM_ROUTE_URL = "https://router.project-osrm.org/route/v1/driving/"
USER_AGENT = "fleet-simulator-route-fetcher/1.0"
REQUEST_INTERVAL_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 30.0
RETRIES = 3
SAVE_EVERY = 10
ROUTES_FILE = Path(__file__).resolve().parent / "data" / "routes.json"
SOURCE = "OSRM demo server (router.project-osrm.org), OpenStreetMap data © OpenStreetMap contributors (ODbL)"

log = logging.getLogger("simulator.osrm")

Pair = tuple[str, str]


def neighbour_pairs(cities: Cities) -> list[tuple[City, City]]:
    """Each pair of neighbour cities once, the city whose name comes first first, sorted by names."""
    pairs = {
        (city, neighbour) if city.name < neighbour.name else (neighbour, city)
        for city in cities
        for neighbour in cities.neighbours(city)
    }
    return sorted(pairs, key=lambda pair: (pair[0].name, pair[1].name))


def route_url(origin: City, destination: City) -> str:
    """OSRM route request (coordinates are longitude,latitude)."""
    a, b = origin.location, destination.location
    return (
        f"{OSRM_ROUTE_URL}{a.longitude:.5f},{a.latitude:.5f};{b.longitude:.5f},{b.latitude:.5f}"
        "?overview=simplified&geometries=polyline&steps=false"
    )


def route_entry(origin: City, destination: City, response: dict) -> dict:
    """The entry of routes.json for one pair, from the OSRM response."""
    if response.get("code") != "Ok" or not response.get("routes"):
        raise ValueError(f"No route from {origin.name} to {destination.name}: {response.get('code')}")
    route = response["routes"][0]
    return {
        "from": origin.name,
        "to": destination.name,
        "distanceKm": round(route["distance"] / 1000, 1),
        "polyline": route["geometry"],
    }


def missing_pairs(pairs: Iterable[tuple[City, City]], entries: dict[Pair, dict]) -> list[tuple[City, City]]:
    return [(a, b) for a, b in pairs if (a.name, b.name) not in entries]


def read_entries(path: Path) -> dict[Pair, dict]:
    if not path.exists():
        return {}
    document = json.loads(path.read_text(encoding="utf-8"))
    return {(entry["from"], entry["to"]): entry for entry in document["routes"]}


def write_entries(path: Path, entries: dict[Pair, dict]) -> None:
    """One route per line, sorted: diffs stay readable when the file is regenerated."""
    lines = [json.dumps(entries[pair], ensure_ascii=False) for pair in sorted(entries)]
    path.write_text(
        '{\n"source": ' + json.dumps(SOURCE) + ',\n"routes": [\n' + ",\n".join(lines) + "\n]\n}\n",
        encoding="utf-8",
    )


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return json.load(response)


def fetch_routes(
    path: Path = ROUTES_FILE,
    cities: Cities | None = None,
    fetch: Callable[[str], dict] = fetch_json,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[Pair, dict]:
    """Fetches the missing routes, one request per second, and saves them as it goes."""
    entries = read_entries(path)
    todo = missing_pairs(neighbour_pairs(cities or load_cities()), entries)
    log.info("%d routes already in %s, %d to fetch", len(entries), path.name, len(todo))
    for count, (origin, destination) in enumerate(todo, start=1):
        for attempt in range(1, RETRIES + 1):
            try:
                entries[(origin.name, destination.name)] = route_entry(
                    origin, destination, fetch(route_url(origin, destination))
                )
                break
            except (urllib.error.URLError, TimeoutError) as error:
                if attempt == RETRIES:
                    write_entries(path, entries)
                    raise
                log.warning("%s → %s failed (%s), retrying", origin.name, destination.name, error)
                sleep(5.0 * attempt)
        if count % SAVE_EVERY == 0:
            write_entries(path, entries)
            log.info("%d / %d routes fetched", count, len(todo))
        sleep(REQUEST_INTERVAL_SECONDS)
    write_entries(path, entries)
    log.info("%d routes in %s", len(entries), path.name)
    return entries


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    fetch_routes()
