"""Fetch two whole tables and join them with nested Python loops instead of an SQL JOIN."""
import random
import sqlite3

META = {"label": "db", "difficulty": "subtle", "cause": "join done in Python after fetching entire tables; should be an indexed SQL JOIN"}


def workload(scale):
    rnd = random.Random(5)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE a (id INTEGER PRIMARY KEY, v INTEGER)")
    con.execute("CREATE TABLE b (id INTEGER PRIMARY KEY, a_id INTEGER, w INTEGER)")
    n = 1500 * scale
    con.executemany("INSERT INTO a VALUES (?, ?)", [(i, rnd.randrange(100)) for i in range(n)])
    con.executemany("INSERT INTO b VALUES (?, ?, ?)", [(i, rnd.randrange(n), rnd.randrange(100)) for i in range(n)])
    rows_a = con.execute("SELECT id, v FROM a").fetchall()
    rows_b = con.execute("SELECT a_id, w FROM b").fetchall()
    total = 0
    for aid, v in rows_a:
        for a_id, w in rows_b:
            if aid == a_id:
                total += v * w
    return total
