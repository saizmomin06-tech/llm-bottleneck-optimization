"""Answer each generated search query by asking five index shards and merging their top results."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "the five shards are asked one after another for every query although the shard calls are independent"}

SHARDS = 5


def ask_shard(shard, query):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("%d/%d" % (shard, query)).encode()).digest()
    return [int.from_bytes(h[i:i + 2], "big") % 10_000 for i in range(0, 6, 2)]


def search(query):
    merged = []
    for shard in range(SHARDS):
        merged += ask_shard(shard, query)
    return sorted(merged)[:5]


def workload(scale):
    results = [search(q) for q in range(20 * scale)]
    return sum(sum(r) for r in results), results[-1]
