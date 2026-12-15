"""Run a generated simulation of account balances for many steps and report a digest of the final balances."""
import hashlib
import json
import os
import tempfile

META = {"label": "io", "difficulty": "subtle", "cause": "the full balance table is written to a file and forced to disk at every step, although only the final state is read"}

ACCOUNTS = 1500


def step(balances, k):
    for j in range(10):
        idx = (k * 31 + j * 17) % ACCOUNTS
        balances[idx] = (balances[idx] + k + j) % 100_003


def run(steps, folder):
    balances = [i * 7 % 1000 for i in range(ACCOUNTS)]
    path = os.path.join(folder, "state.json")
    for k in range(steps):
        step(balances, k)
        with open(path, "w") as f:
            json.dump(balances, f)
            f.flush()
            os.fsync(f.fileno())
    with open(path) as f:
        return json.load(f)


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        final = run(80 * scale, d)
    return hashlib.sha256(json.dumps(final).encode()).hexdigest()[:16], sum(final)
