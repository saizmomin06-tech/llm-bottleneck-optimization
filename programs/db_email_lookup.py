"""Look up generated e-mail addresses in a sqlite table and total the ages of the people found."""
import random
import sqlite3

META = {"label": "db", "difficulty": "obvious", "cause": "unindexed text lookup scans the whole table for every query"}


def build(rnd, n):
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER, email TEXT, age INTEGER)")
    ids = rnd.sample(range(10 * n), n)
    con.executemany("INSERT INTO users VALUES (?, ?, ?)",
                    [(i, "user%d@example.com" % ids[i], rnd.randrange(18, 80)) for i in range(n)])
    return con


def workload(scale):
    rnd = random.Random(2)
    n = 30000
    con = build(rnd, n)
    found = 0
    total = 0
    for _ in range(400 * scale):
        target = "user%d@example.com" % rnd.randrange(10 * n)
        row = con.execute("SELECT age FROM users WHERE email = ?", (target,)).fetchone()
        if row:
            found += 1
            total += row[0]
    return found, total
