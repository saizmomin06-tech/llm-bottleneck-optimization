"""Look up users by email in a table that has no index on that column."""
import random
import sqlite3

META = {"label": "db", "difficulty": "obvious", "cause": "full table scan on every lookup; missing index"}


def workload(scale):
    rnd = random.Random(2)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER, email TEXT, age INTEGER)")
    rows = [(i, "user%d@example.com" % i, rnd.randrange(18, 80)) for i in range(30000)]
    con.executemany("INSERT INTO users VALUES (?, ?, ?)", rows)
    found = 0
    for _ in range(300 * scale):
        target = "user%d@example.com" % rnd.randrange(30000)
        if con.execute("SELECT id FROM users WHERE email = ?", (target,)).fetchone():
            found += 1
    return found
