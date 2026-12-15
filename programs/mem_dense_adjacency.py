"""Compute the number of links at each node of a generated network given as a list of links."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "the links are stored in a dense node-by-node int64 table, so memory grows with nodes squared although there are only a few links per node"}


def make_links(nodes, per_node, seed):
    rng = np.random.default_rng(seed)
    src = np.repeat(np.arange(nodes), per_node)
    dst = rng.integers(0, nodes, size=nodes * per_node)
    return src, dst


def degrees(nodes, src, dst):
    adj = np.zeros((nodes, nodes), dtype=np.int64)
    adj[src, dst] = 1
    adj[dst, src] = 1
    return adj.sum(axis=1)


def workload(scale):
    nodes = 3000 + 1000 * scale
    src, dst = make_links(nodes, 5, 23)
    d = degrees(nodes, src, dst)
    return int(d.sum()), int(d.max()), int(d[nodes // 2])
