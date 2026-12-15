"""Build an order report: for every order look up its customer discount, its items and the regional fee."""
import random
import sqlite3

META = {"label": "db", "difficulty": "subtle", "cause": "N+1 pattern: three queries per order, one of them an unindexed scan of the items table"}


def build(rnd, n_orders):
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE customers (id INTEGER PRIMARY KEY, region INTEGER, discount INTEGER);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER);
        CREATE TABLE items (order_id INTEGER, price_cents INTEGER, qty INTEGER);
        CREATE TABLE fees (region INTEGER PRIMARY KEY, fee_cents INTEGER);
    """)
    con.executemany("INSERT INTO customers VALUES (?, ?, ?)",
                    [(i, rnd.randrange(8), rnd.randrange(0, 30)) for i in range(500)])
    con.executemany("INSERT INTO fees VALUES (?, ?)", [(r, 100 + 25 * r) for r in range(8)])
    con.executemany("INSERT INTO orders VALUES (?, ?)", [(i, rnd.randrange(500)) for i in range(n_orders)])
    con.executemany("INSERT INTO items VALUES (?, ?, ?)",
                    [(i, rnd.randrange(100, 5000), rnd.randrange(1, 5)) for i in range(n_orders)
                     for _ in range(rnd.randrange(1, 6))])
    return con


def workload(scale):
    rnd = random.Random(9)
    con = build(rnd, 1500 * scale)
    total = 0
    for (oid, cid) in con.execute("SELECT id, customer_id FROM orders").fetchall():
        region, discount = con.execute("SELECT region, discount FROM customers WHERE id = ?", (cid,)).fetchone()
        (fee,) = con.execute("SELECT fee_cents FROM fees WHERE region = ?", (region,)).fetchone()
        subtotal = 0
        for price, qty in con.execute("SELECT price_cents, qty FROM items WHERE order_id = ?", (oid,)):
            subtotal += price * qty
        total += subtotal * (100 - discount) // 100 + fee
    return total
