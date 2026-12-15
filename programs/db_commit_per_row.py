"""Insert rows into an on-disk SQLite database, committing after every row."""
import os
import sqlite3
import tempfile

META = {"label": "db", "difficulty": "subtle", "cause": "one transaction per row; each commit forces a disk sync (may measure like I/O)"}


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        con = sqlite3.connect(os.path.join(d, "t.db"))
        con.execute("CREATE TABLE log (id INTEGER PRIMARY KEY, msg TEXT)")
        con.commit()
        for i in range(400 * scale):
            con.execute("INSERT INTO log (msg) VALUES (?)", ("row %d" % i,))
            con.commit()
        count = con.execute("SELECT COUNT(*) FROM log").fetchone()[0]
        con.close()
        return count
