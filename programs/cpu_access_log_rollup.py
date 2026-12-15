"""Roll up a seeded web access log into per-endpoint request, error and latency totals."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "per-endpoint totals live in a list of rows that is scanned linearly for every log line instead of being looked up in a dict"}

METHODS = ("GET", "POST", "PUT", "DELETE")
STATUSES = (200, 200, 200, 201, 204, 301, 404, 500, 503)


def make_lines(count, seed):
    rng = random.Random(seed)
    lines = []
    for i in range(count):
        bits = rng.getrandbits(48)
        path = "/svc%02d/res%02d" % (bits % 40, (bits >> 6) % 15)
        lines.append("2024-05-%02dT%02d:%02d:%02d %s %s %d %d" % (
            1 + i % 28, (bits >> 10) % 24, (bits >> 15) % 60, (bits >> 21) % 60,
            METHODS[(bits >> 27) % 4], path, STATUSES[(bits >> 29) % 9], 5 + (bits >> 33) % 895))
    return lines


def parse_line(line):
    stamp, method, path, status, millis = line.split(" ")
    return stamp, method, path, int(status), int(millis)


def rollup(lines):
    table = []
    for line in lines:
        stamp, method, path, status, millis = parse_line(line)
        for row in table:
            if row[0] == path:
                break
        else:
            row = [path, 0, 0, 0]
            table.append(row)
        row[1] += 1
        if status >= 500:
            row[2] += 1
        row[3] += millis
    return table


def busiest(table, count):
    ranked = sorted(table, key=lambda row: (-row[1], row[0]))
    return ranked[:count]


def workload(scale):
    lines = make_lines(30000 * scale, 101)
    table = rollup(lines)
    top = busiest(table, 10)
    digest = 0
    for path, hits, errors, millis in top:
        digest = (digest * 1000003 + hits * 31 + errors * 7 + millis) % 998244353
    return (len(table), sum(row[1] for row in table), sum(row[2] for row in table), digest)
