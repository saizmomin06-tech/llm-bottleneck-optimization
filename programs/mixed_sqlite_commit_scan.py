"""Record generated events in an on-disk sqlite file, then total each category with a Python-side pass."""
import os
import random
import sqlite3
import tempfile

META = {"label": "mixed", "difficulty": "subtle", "cause": "every early event is committed on its own (disk waits), then the whole table is pulled into Python and totalled with a nested loop (CPU)"}


def record_events(con, rnd, count):
    for i in range(count):
        con.execute("INSERT INTO events VALUES (?, ?, ?)", (i, rnd.randrange(60), rnd.randrange(1000)))
        con.commit()


def bulk_load(con, rnd, count):
    rows = [(100_000 + i, rnd.randrange(60), rnd.randrange(1000)) for i in range(count)]
    con.executemany("INSERT INTO events VALUES (?, ?, ?)", rows)
    con.commit()


def totals(con):
    rows = con.execute("SELECT category, amount FROM events").fetchall()
    out = {}
    for c in sorted({r[0] for r in rows}):
        out[c] = sum(r[1] for r in rows if r[0] == c)
    return out


def workload(scale):
    rnd = random.Random(52)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        con = sqlite3.connect(os.path.join(d, "events.db"))
        con.execute("CREATE TABLE events (id INTEGER, category INTEGER, amount INTEGER)")
        con.commit()
        record_events(con, rnd, 80 * scale)
        bulk_load(con, rnd, 180_000 * scale)
        result = totals(con)
        con.close()
    return sorted(result.items())[:10], sum(result.values())
