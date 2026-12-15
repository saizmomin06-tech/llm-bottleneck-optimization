"""Order fulfilment engine: price orders with discount rules, allocate stock across warehouses, invoice and audit."""
import hashlib
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "the discount rule for every order line is found by scanning the whole rule list, the warehouse choice re-sorts and re-scans all warehouses for every line, and the audit compares every invoice with every other invoice"}

CATEGORIES = ["tools", "toys", "books", "garden", "kitchen", "sports", "pets", "office"]


# ---------------------------------------------------------------- reference data
def make_catalog(n_items, seed=5):
    rnd = random.Random(seed)
    catalog = {}
    for i in range(n_items):
        sku = "SKU%05d" % i
        catalog[sku] = {"category": rnd.choice(CATEGORIES), "price_cents": rnd.randrange(150, 9000),
                        "weight_g": rnd.randrange(50, 5000)}
    return catalog


def make_rules(catalog, n_rules, seed=6):
    rnd = random.Random(seed)
    skus = sorted(catalog)
    rules = []
    for r in range(n_rules):
        rules.append({"sku": rnd.choice(skus), "min_qty": rnd.choice([1, 2, 3, 5, 10]),
                      "pct": rnd.choice([5, 10, 15, 20]), "id": r})
    return rules


def make_warehouses(catalog, n_wh, seed=7):
    rnd = random.Random(seed)
    skus = sorted(catalog)
    warehouses = []
    for w in range(n_wh):
        stock = {sku: rnd.randrange(0, 9) for sku in skus if rnd.random() < 0.6}
        warehouses.append({"name": "WH%02d" % w, "distance": rnd.randrange(10, 900), "stock": stock})
    return warehouses


def make_orders(catalog, n_orders, seed=8):
    rnd = random.Random(seed)
    skus = sorted(catalog)
    orders = []
    for o in range(n_orders):
        lines = []
        for _ in range(rnd.randrange(1, 6)):
            lines.append((rnd.choice(skus), rnd.randrange(1, 8)))
        orders.append({"id": "ORD%06d" % o, "customer": "C%04d" % rnd.randrange(0, 900), "lines": lines})
    return orders


# ---------------------------------------------------------------- pricing
def best_discount(rules, sku, qty):
    best = 0
    for rule in rules:
        if rule["sku"] == sku and qty >= rule["min_qty"] and rule["pct"] > best:
            best = rule["pct"]
    return best


def price_line(catalog, rules, sku, qty):
    base = catalog[sku]["price_cents"] * qty
    pct = best_discount(rules, sku, qty)
    return base - base * pct // 100


def shipping_cents(catalog, lines):
    grams = sum(catalog[sku]["weight_g"] * qty for sku, qty in lines)
    if grams < 1000:
        return 499
    if grams < 5000:
        return 899
    return 1499 + (grams - 5000) // 1000 * 100


def tax_cents(subtotal):
    return subtotal * 13 // 100


# ---------------------------------------------------------------- allocation
def pick_warehouse(warehouses, sku, qty):
    ranked = sorted(warehouses, key=lambda w: (w["distance"], w["name"]))
    for wh in ranked:
        if wh["stock"].get(sku, 0) >= qty:
            return wh
    return None


def allocate(warehouses, lines):
    plan = []
    backordered = 0
    for sku, qty in lines:
        wh = pick_warehouse(warehouses, sku, qty)
        if wh is None:
            backordered += 1
            continue
        wh["stock"][sku] -= qty
        plan.append((wh["name"], sku, qty))
    return plan, backordered


# ---------------------------------------------------------------- invoicing
def make_invoice(catalog, rules, order, warehouses):
    subtotal = 0
    for sku, qty in order["lines"]:
        subtotal += price_line(catalog, rules, sku, qty)
    ship = shipping_cents(catalog, order["lines"])
    tax = tax_cents(subtotal)
    plan, backordered = allocate(warehouses, order["lines"])
    return {"order": order["id"], "customer": order["customer"], "subtotal": subtotal, "ship": ship,
            "tax": tax, "total": subtotal + ship + tax, "plan": plan, "backordered": backordered}


def invoice_signature(inv):
    raw = "%s|%s|%d|%d" % (inv["order"], inv["customer"], inv["total"], len(inv["plan"]))
    return hashlib.md5(raw.encode()).hexdigest()[:8]


# ---------------------------------------------------------------- audit and reporting
def audit_duplicates(invoices):
    suspicious = 0
    for i in range(len(invoices)):
        for j in range(i + 1, len(invoices)):
            a, b = invoices[i], invoices[j]
            if a["customer"] == b["customer"] and a["total"] // 20000 == b["total"] // 20000:
                suspicious += 1
    return suspicious


def revenue_by_customer(invoices):
    totals = {}
    for inv in invoices:
        totals[inv["customer"]] = totals.get(inv["customer"], 0) + inv["total"]
    return totals


def top_customers(totals, k=5):
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


def warehouse_load(invoices):
    load = {}
    for inv in invoices:
        for name, _sku, qty in inv["plan"]:
            load[name] = load.get(name, 0) + qty
    return sorted(load.items())


def workload(scale):
    catalog = make_catalog(1200)
    rules = make_rules(catalog, 1500 * scale)
    warehouses = make_warehouses(catalog, 12)
    orders = make_orders(catalog, 1100 * scale)
    invoices = [make_invoice(catalog, rules, o, warehouses) for o in orders]
    sigs = "".join(invoice_signature(i) for i in invoices)
    digest = hashlib.sha256(sigs.encode()).hexdigest()[:12]
    revenue = sum(i["total"] for i in invoices)
    back = sum(i["backordered"] for i in invoices)
    suspicious = audit_duplicates(invoices)
    tops = top_customers(revenue_by_customer(invoices))
    return digest, revenue, back, suspicious, tops, warehouse_load(invoices)
