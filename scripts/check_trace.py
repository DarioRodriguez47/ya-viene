"""Posts one position and asserts that one trace holds ingestion, tracking and live.

Needs the stack started with infra/observability.env; standard library only.
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable
from datetime import UTC, datetime

EDGE = os.environ.get("EDGE_URL", "http://localhost:8080")
GRAFANA = os.environ.get("GRAFANA_URL", "http://localhost:3300")
TEMPO = f"{GRAFANA}/api/datasources/proxy/uid/tempo/api"
DEVICE_KEY = os.environ.get("DEVICE_KEY", "local-demo-key")
EXPECTED = {"ingestion", "tracking", "live"}
WAIT_SECONDS = 60


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=5) as response:
        return json.load(response)


def post_position() -> str:
    """A bus of its own at the start of a real line, so tracking accepts it."""
    line = get(f"{EDGE}/api/network/v1/lines")[0]
    direction = get(f"{EDGE}/api/network/v1/lines/{line['id']}")["directions"][0]
    longitude, latitude = direction["path"][0]
    vehicle = f"TRACE-{uuid.uuid4().hex[:8].upper()}"
    position = {
        "vehicleId": vehicle,
        "tripId": str(uuid.uuid4()),
        "lineId": line["id"],
        "direction": direction["direction"],
        "recordedAt": datetime.now(UTC).isoformat(),
        "latitude": latitude,
        "longitude": longitude,
        "speedKmh": 20,
    }
    request = urllib.request.Request(
        f"{EDGE}/api/ingestion/v1/positions",
        data=json.dumps({"positions": [position]}).encode(),
        headers={"X-Device-Key": DEVICE_KEY, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        receipt = json.load(response)
    if receipt["accepted"] != 1:
        sys.exit(f"the position was not accepted: {receipt}")
    return vehicle


def services_of(trace_id: str) -> set[str]:
    return {
        attribute["value"]["stringValue"]
        for batch in get(f"{TEMPO}/traces/{trace_id}")["batches"]
        for attribute in batch["resource"]["attributes"]
        if attribute["key"] == "service.name"
    }


def find_trace(vehicle: str) -> tuple[str, set[str]] | None:
    query = urllib.parse.urlencode({"q": f'{{span.vehicle.id="{vehicle}"}}'})
    for found in get(f"{TEMPO}/search?{query}").get("traces", []):
        services = services_of(found["traceID"])
        if services >= EXPECTED:
            return found["traceID"], services
    return None


def eventually[T](probe: Callable[[], T | None]) -> T | None:
    """Spans are exported in batches and indexed a moment later."""
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        found = probe()
        if found:
            return found
        time.sleep(2)
    return None


def main() -> None:
    vehicle = post_position()
    found = eventually(lambda: find_trace(vehicle))
    if not found:
        sys.exit(f"no trace of {vehicle} holds {sorted(EXPECTED)}")
    trace_id, services = found
    print(f"{vehicle}: trace {trace_id} holds {', '.join(sorted(services))}")


if __name__ == "__main__":
    main()
