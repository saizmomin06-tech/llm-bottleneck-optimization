"""Make requests one after another, each waiting on a (simulated) 20 ms network round trip."""
import json
import time

META = {"label": "io", "difficulty": "obvious", "cause": "sequential blocking calls to a remote service (latency simulated with sleep)"}


def fake_request(i):
    time.sleep(0.02)
    return json.loads(json.dumps({"id": i, "ok": True}))


def workload(scale):
    return sum(fake_request(i)["id"] for i in range(15 * scale))
