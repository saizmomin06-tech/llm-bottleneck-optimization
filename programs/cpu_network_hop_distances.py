"""Compute hop counts from seeded source nodes across several random service networks."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "the breadth-first search tests visited nodes with a membership scan over a growing list, making every edge check linear"}


def build_network(nodes, extra_links, seed):
    rng = random.Random(seed)
    adjacency = [[] for _ in range(nodes)]
    for v in range(1, nodes):
        u = rng.randrange(v)
        adjacency[u].append(v)
        adjacency[v].append(u)
    for _ in range(extra_links):
        a = rng.randrange(nodes)
        b = rng.randrange(nodes)
        if a != b:
            adjacency[a].append(b)
            adjacency[b].append(a)
    for neighbours in adjacency:
        neighbours.sort()
    return adjacency


def hop_distances(adjacency, source):
    dist = {source: 0}
    seen = [source]
    frontier = [source]
    while frontier:
        following = []
        for u in frontier:
            for v in adjacency[u]:
                if v not in seen:
                    seen.append(v)
                    dist[v] = dist[u] + 1
                    following.append(v)
        frontier = following
    return dist


def degree_histogram(adjacency):
    degrees = sorted(len(neighbours) for neighbours in adjacency)
    histogram = {}
    for d in degrees:
        histogram[d] = histogram.get(d, 0) + 1
    return histogram


def workload(scale):
    total_hops = 0
    reach = 0
    farthest = 0
    busiest = 0
    for index in range(scale):
        adjacency = build_network(2600, 2800, 40 + index)
        busiest += max(degree_histogram(adjacency))
        for source in (0, 733 + index, 1800):
            dist = hop_distances(adjacency, source)
            reach += len(dist)
            total_hops += sum(dist.values())
            farthest = max(farthest, max(dist.values()))
    return (reach, total_hops, farthest, busiest)
