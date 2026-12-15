"""Fetch each order's items with a separate query instead of one JOIN (the N+1 pattern)."""
import random
import sqlite3

META = {"label": "db", "difficulty": "subtle", "cause": "N+1 query pattern; thousands of tiny queries instead of one join"}


def workload(scale):
    rnd = random.Random(4)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer INTEGER)")
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, order_id INTEGER, price REAL)")
    con.execute("CREATE INDEX ix_items_order ON items(order_id)")
    n_orders = 15000 * scale
    con.executemany("INSERT INTO orders VALUES (?, ?)", [(i, rnd.randrange(1000)) for i in range(n_orders)])
    con.executemany(
        "INSERT INTO items (order_id, price) VALUES (?, ?)",
        [(i, round(rnd.random() * 100, 2)) for i in range(n_orders) for _ in range(3)],
    )
    total = 0.0
    for (oid,) in con.execute("SELECT id FROM orders").fetchall():
        for (price,) in con.execute("SELECT price FROM items WHERE order_id = ?", (oid,)):
            total += price
    return round(total, 2)
