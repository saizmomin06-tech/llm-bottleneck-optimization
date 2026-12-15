"""Apply a stream of score updates and record the top five players after every small batch."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "the full score table is re-sorted after every batch just to read the top five, instead of maintaining the leaders incrementally"}


def make_players(count):
    return ["player%04d" % i for i in range(count)]


def make_updates(names, count, seed):
    rng = random.Random(seed)
    return [(names[rng.randrange(len(names))], rng.randrange(1, 50)) for _ in range(count)]


def top_players(scores, k):
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:k]


def score_spread(scores):
    ordered = sorted(scores.values())
    return ordered[-1] - ordered[0], ordered[len(ordered) // 2]


def workload(scale):
    names = make_players(2500)
    scores = {name: 0 for name in names}
    updates = make_updates(names, 2000 * scale, 17)
    digest = 0
    for i, (name, delta) in enumerate(updates, 1):
        scores[name] += delta
        if i % 4 == 0:
            for who, points in top_players(scores, 5):
                digest = (digest * 7 + int(who[6:]) + points) % 1000003
    return (digest, score_spread(scores), top_players(scores, 3))
