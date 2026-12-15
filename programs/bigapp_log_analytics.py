"""Web access-log analytics: parse, clean, sessionize, rank pages, summarise latency and build a report."""
import hashlib
import random
from collections import defaultdict

META = {"label": "cpu", "difficulty": "subtle", "cause": "three of the many stages are quadratic: duplicate removal checks membership in a list, the top-pages ranking recounts every path for every distinct path, and the latency percentiles re-sort the whole window for each query"}

PATHS = ["/", "/home", "/search", "/product/%d", "/cart", "/checkout", "/account", "/help/%d", "/blog/%d", "/api/items/%d"]
AGENTS = ["Mozilla/5.0", "curl/8.1", "Googlebot/2.1", "Safari/17.0", "Edge/120.0"]
STATUS = [200, 200, 200, 200, 301, 304, 404, 500]


# ---------------------------------------------------------------- data generation
def make_logs(n, seed=11):
    rnd = random.Random(seed)
    lines = []
    clock = 1_700_000_000
    for i in range(n):
        clock += rnd.randrange(0, 4)
        user = "u%d" % rnd.randrange(0, max(50, n // 25))
        tpl = rnd.choice(PATHS)
        path = tpl % rnd.randrange(0, 400) if "%d" in tpl else tpl
        status = rnd.choice(STATUS)
        ms = int(rnd.lognormvariate(4.2, 0.8))
        agent = rnd.choice(AGENTS)
        lines.append("%d|%s|GET|%s|%d|%d|%s" % (clock, user, path, status, ms, agent))
        if rnd.random() < 0.08:
            lines.append(lines[-1])  # exact duplicate from a retry
    return lines


# ---------------------------------------------------------------- parsing and cleaning
def parse_line(line):
    parts = line.split("|")
    if len(parts) != 7:
        return None
    ts, user, method, path, status, ms, agent = parts
    return {"ts": int(ts), "user": user, "method": method, "path": path,
            "status": int(status), "ms": int(ms), "agent": agent}


def parse_all(lines):
    events = []
    for line in lines:
        ev = parse_line(line)
        if ev is not None:
            events.append(ev)
    return events


def normalize_path(path):
    if path.startswith("/product/"):
        return "/product/:id"
    if path.startswith("/help/"):
        return "/help/:id"
    if path.startswith("/blog/"):
        return "/blog/:id"
    if path.startswith("/api/items/"):
        return "/api/items/:id"
    return path


def drop_bots(events):
    return [e for e in events if "bot" not in e["agent"].lower()]


def drop_duplicates(events):
    unique = []
    for e in events:
        key = (e["ts"], e["user"], e["path"], e["status"], e["ms"])
        if key not in unique:
            unique.append(key)
    return len(events) - len(unique), unique


def validate(events):
    bad = 0
    for e in events:
        if e["ms"] < 0 or e["status"] < 100 or e["status"] > 599:
            bad += 1
    return bad


# ---------------------------------------------------------------- sessions
def group_by_user(events):
    groups = defaultdict(list)
    for e in events:
        groups[e["user"]].append(e)
    return groups


def split_sessions(user_events, gap=30):
    user_events = sorted(user_events, key=lambda e: e["ts"])
    sessions = []
    current = []
    last = None
    for e in user_events:
        if last is not None and e["ts"] - last > gap:
            sessions.append(current)
            current = []
        current.append(e)
        last = e["ts"]
    if current:
        sessions.append(current)
    return sessions


def session_stats(groups):
    total = 0
    longest = 0
    bounces = 0
    for user in sorted(groups):
        for s in split_sessions(groups[user]):
            total += 1
            longest = max(longest, len(s))
            if len(s) == 1:
                bounces += 1
    return total, longest, bounces


# ---------------------------------------------------------------- page ranking
def top_pages(events, k=5):
    paths = [e["path"] for e in events]
    counts = {}
    for p in paths:
        if p not in counts:
            counts[p] = paths.count(p)
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[:k]


def error_rate_by_path(events):
    seen = defaultdict(lambda: [0, 0])
    for e in events:
        p = normalize_path(e["path"])
        seen[p][0] += 1
        if e["status"] >= 500:
            seen[p][1] += 1
    return {p: round(100.0 * bad / total, 2) for p, (total, bad) in seen.items()}


# ---------------------------------------------------------------- latency percentiles
def percentile(values, q):
    ordered = sorted(values)
    if not ordered:
        return 0
    idx = min(len(ordered) - 1, int(q / 100.0 * len(ordered)))
    return ordered[idx]


def rolling_percentiles(events, window=1500, step=10):
    latencies = [e["ms"] for e in events]
    out = []
    for start in range(0, max(1, len(latencies) - window), step):
        chunk = latencies[start:start + window]
        out.append((percentile(chunk, 50), percentile(chunk, 90), percentile(chunk, 99)))
    return out


def summarise_latency(rolls):
    if not rolls:
        return (0, 0, 0)
    n = len(rolls)
    return (sum(r[0] for r in rolls) // n, sum(r[1] for r in rolls) // n, sum(r[2] for r in rolls) // n)


# ---------------------------------------------------------------- report
def format_row(name, value):
    return "%-24s %s" % (name, value)


def build_report(sections):
    lines = []
    for title, body in sections:
        lines.append("== %s ==" % title)
        for name, value in body:
            lines.append(format_row(name, value))
    return "\n".join(lines)


def checksum(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def workload(scale):
    lines = make_logs(5000 * scale)
    events = parse_all(lines)
    events = drop_bots(events)
    removed, keys = drop_duplicates(events)
    bad = validate(events)
    groups = group_by_user(events)
    total, longest, bounces = session_stats(groups)
    pages = top_pages(events)
    errs = error_rate_by_path(events)
    rolls = rolling_percentiles(events)
    p50, p90, p99 = summarise_latency(rolls)
    report = build_report([
        ("traffic", [("events", len(events)), ("duplicates removed", removed), ("invalid", bad)]),
        ("sessions", [("sessions", total), ("longest", longest), ("bounces", bounces)]),
        ("pages", [(p, c) for p, c in pages]),
        ("errors", sorted(errs.items())[:5]),
        ("latency", [("p50", p50), ("p90", p90), ("p99", p99)]),
    ])
    return checksum(report), len(keys), total, p99
