"""Customer data sync: pull profiles and balances from remote services, stage them to disk, reconcile and publish a manifest."""
import hashlib
import json
import os
import random
import tempfile
import time

META = {"label": "io", "difficulty": "subtle", "cause": "profile and balance requests to the remote services are issued strictly one after another although they are independent, and every staged record is forced to disk with its own fsync before the next is written"}

REGIONS = ["east", "west", "north", "south", "central"]


# ---------------------------------------------------------------- remote services (simulated latency)
def fetch_profile(customer_id):
    time.sleep(0.004)  # stands in for the profile service round trip
    h = hashlib.sha256(("profile-%d" % customer_id).encode()).digest()
    return {"id": customer_id, "region": REGIONS[h[0] % len(REGIONS)], "tier": h[1] % 4, "age": 18 + h[2] % 60}


def fetch_balance(customer_id):
    time.sleep(0.003)  # stands in for the ledger service round trip
    h = hashlib.sha256(("balance-%d" % customer_id).encode()).digest()
    return int.from_bytes(h[:3], "big") % 500000


def fetch_flags(customer_id):
    time.sleep(0.002)  # stands in for the risk service round trip
    h = hashlib.sha256(("flags-%d" % customer_id).encode()).digest()
    return [name for bit, name in enumerate(["vip", "watch", "frozen"]) if h[3] >> bit & 1]


# ---------------------------------------------------------------- pulling
def pull_customer(customer_id):
    profile = fetch_profile(customer_id)
    balance = fetch_balance(customer_id)
    flags = fetch_flags(customer_id)
    return {"profile": profile, "balance": balance, "flags": flags}


def pull_all(ids):
    return [pull_customer(i) for i in ids]


# ---------------------------------------------------------------- local processing
def classify(record):
    tier = record["profile"]["tier"]
    bal = record["balance"]
    if "frozen" in record["flags"]:
        return "blocked"
    if tier >= 3 and bal > 250000:
        return "premium"
    if bal < 20000:
        return "low"
    return "standard"


def region_totals(records):
    totals = {}
    for r in records:
        region = r["profile"]["region"]
        totals[region] = totals.get(region, 0) + r["balance"]
    return dict(sorted(totals.items()))


def segment_counts(records):
    counts = {}
    for r in records:
        seg = classify(r)
        counts[seg] = counts.get(seg, 0) + 1
    return dict(sorted(counts.items()))


def age_buckets(records):
    buckets = {}
    for r in records:
        b = r["profile"]["age"] // 10 * 10
        buckets[b] = buckets.get(b, 0) + 1
    return dict(sorted(buckets.items()))


# ---------------------------------------------------------------- staging to disk
def stage_records(folder, records):
    for r in records:
        path = os.path.join(folder, "c%06d.json" % r["profile"]["id"])
        with open(path, "w") as f:
            json.dump(r, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())


def read_back(folder, ids):
    total = 0
    for i in ids:
        with open(os.path.join(folder, "c%06d.json" % i)) as f:
            total += json.load(f)["balance"]
    return total


def write_manifest(folder, records):
    entries = [{"id": r["profile"]["id"], "segment": classify(r)} for r in records]
    path = os.path.join(folder, "manifest.json")
    with open(path, "w") as f:
        json.dump(entries, f)
        f.flush()
        os.fsync(f.fileno())
    return len(entries)


def manifest_digest(folder):
    with open(os.path.join(folder, "manifest.json"), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def workload(scale):
    rnd = random.Random(17)
    ids = sorted(rnd.sample(range(1, 100000), 60 * scale))
    records = pull_all(ids)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        stage_records(d, records)
        staged_total = read_back(d, ids)
        n = write_manifest(d, records)
        digest = manifest_digest(d)
    return (staged_total, n, digest, region_totals(records), segment_counts(records), age_buckets(records))
