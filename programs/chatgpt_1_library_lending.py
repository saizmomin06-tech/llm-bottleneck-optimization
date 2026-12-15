"""Processes a library's members, catalog, loans, fines, and overdue reports."""
import random
from collections import defaultdict

META = {"label": "cpu", "difficulty": "subtle", "cause": "Loan enrichment searches the full catalog for each loan, and member summaries rescan all loans for every member."}

CURRENT_DAY = 420

def make_branches():
    return [
        (1, "Central Library", "North"), (2, "Riverside Library", "East"),
        (3, "West End Library", "West"), (4, "University Library", "South"),
        (5, "Harbour Library", "Central"), (6, "Garden Library", "North"),
    ]

def make_members(scale):
    rng = random.Random(411)
    given_names = ["Avery", "Morgan", "Jordan", "Riley", "Casey", "Taylor", "Quinn", "Jamie", "Drew", "Rowan", "Emery", "Cameron"]
    family_names = ["Bennett", "Patel", "Wong", "Foster", "Singh", "Reed", "Brooks", "Cruz", "Morris", "Hayes", "Khan", "Price"]
    tiers = ["standard", "student", "premium"]
    members = []
    for member_id in range(1, 1500 * scale + 1):
        name = f"{rng.choice(given_names)} {rng.choice(family_names)} {member_id}"
        tier = rng.choice(tiers)
        branch_id = rng.randint(1, 6)
        joined_day = rng.randint(1, 180)
        members.append((member_id, name, tier, branch_id, joined_day))
    return members

def make_books(scale):
    rng = random.Random(827)
    first_words = ["Hidden", "Quiet", "Silver", "Open", "Distant", "Bright", "Winter", "Ancient", "Broken", "Golden", "Forgotten", "Northern"]
    second_words = ["Garden", "Harbour", "Signal", "River", "Archive", "Journey", "Map", "Window", "Forest", "Clock", "Station", "Promise"]
    authors = ["A. Moore", "J. Chen", "R. Ahmed", "S. Martin", "L. Wilson", "M. Garcia", "T. Brown", "N. Shah"]
    categories = ["fiction", "history", "science", "travel", "biography", "technology"]
    books = []
    for offset in range(1500 * scale):
        book_id = 100000 + offset
        title = f"{rng.choice(first_words)} {rng.choice(second_words)} {rng.randint(10, 999)}"
        author = rng.choice(authors)
        category = rng.choice(categories)
        replacement_cost = rng.randint(900, 8500)
        branch_id = rng.randint(1, 6)
        books.append((book_id, title, author, category, replacement_cost, branch_id))
    return books

def make_loans(scale, member_count, book_count):
    rng = random.Random(1291)
    loans = []
    for offset in range(8500 * scale):
        loan_id = 500000 + offset
        member_id = rng.randint(1, member_count)
        book_id = 100000 + rng.randrange(book_count)
        checkout_day = rng.randint(175, 405)
        due_day = checkout_day + rng.choice((14, 21, 28))
        renewals = rng.choice((0, 0, 0, 1, 2))
        if rng.random() < 0.19:
            returned_day = None
        else:
            candidate = due_day + rng.randint(-6, 34)
            returned_day = candidate if checkout_day < candidate <= CURRENT_DAY else None
        loans.append((loan_id, member_id, book_id, checkout_day, due_day, returned_day, renewals))
    return loans

def make_payments(scale, member_count):
    rng = random.Random(1777)
    payments = []
    for offset in range(6000 * scale):
        payment_id = 800000 + offset
        member_id = rng.randint(1, member_count)
        amount = rng.randint(100, 2600)
        payment_day = rng.randint(250, CURRENT_DAY)
        payments.append((payment_id, member_id, amount, payment_day))
    return payments

def build_fine_policy():
    return {"standard": 25, "student": 12, "premium": 18}

def index_members(members):
    return {member[0]: member for member in members}

def lookup_book(book_id, books):
    for book in books:
        if book[0] == book_id:
            return book
    raise LookupError(f"Unknown book: {book_id}")

def fine_for_loan(due_day, returned_day, renewals, tier, replacement_cost, policy):
    adjusted_due = due_day + renewals * 7
    finish_day = CURRENT_DAY if returned_day is None else returned_day
    overdue_days = max(0, finish_day - adjusted_due)
    maximum_fine = max(100, replacement_cost // 3)
    fine = min(overdue_days * policy[tier], maximum_fine)
    return adjusted_due, overdue_days, fine

def enrich_loans(loans, books, member_index, policy):
    enriched = []
    for loan in loans:
        loan_id, member_id, book_id, checkout_day, due_day, returned_day, renewals = loan
        member = member_index[member_id]
        book = lookup_book(book_id, books)
        adjusted_due, overdue_days, fine = fine_for_loan(due_day, returned_day, renewals, member[2], book[4], policy)
        enriched.append((loan_id, member_id, member[1], member[2], book_id, book[1], book[2], book[3], book[4], checkout_day, adjusted_due, returned_day, overdue_days, fine, book[5], member[3]))
    return enriched

def summarize_members(members, enriched):
    summaries = []
    for member in members:
        member_id, name, tier, home_branch, joined_day = member
        loan_count = 0
        overdue_count = 0
        total_fines = 0
        late_returns = 0
        for loan in enriched:
            if loan[1] == member_id:
                loan_count += 1
                total_fines += loan[13]
                if loan[12] > 0:
                    overdue_count += 1
                    if loan[11] is not None:
                        late_returns += 1
        summaries.append((member_id, name, tier, home_branch, joined_day, loan_count, overdue_count, late_returns, total_fines))
    return summaries

def aggregate_payments(payments):
    totals = defaultdict(int)
    counts = defaultdict(int)
    latest = defaultdict(lambda: (0, 0))
    for payment_id, member_id, amount, payment_day in payments:
        totals[member_id] += amount
        counts[member_id] += 1
        if (payment_day, payment_id) > latest[member_id]:
            latest[member_id] = (payment_day, payment_id)
    return totals, counts, latest

def apply_payments(summaries, payment_data):
    totals, counts, latest = payment_data
    updated = []
    for row in summaries:
        member_id, name, tier, branch_id, joined_day, loan_count, overdue_count, late_returns, fines = row
        paid = min(fines, totals[member_id])
        outstanding = fines - paid
        latest_day, latest_id = latest[member_id]
        updated.append((member_id, name, tier, branch_id, joined_day, loan_count, overdue_count, late_returns, fines, paid, outstanding, counts[member_id], latest_day, latest_id))
    return updated

def select_current_overdue(enriched):
    rows = [loan for loan in enriched if loan[11] is None and loan[12] > 0]
    rows.sort(key=lambda row: (-row[13], row[10], row[0]))
    return rows

def group_overdue_by_branch(overdue_rows, branches):
    grouped = {branch[0]: {"name": branch[1], "region": branch[2], "loans": 0, "fines": 0, "members": 0} for branch in branches}
    member_ids = {branch[0]: {} for branch in branches}
    for loan in overdue_rows:
        branch_id = loan[14]
        grouped[branch_id]["loans"] += 1
        grouped[branch_id]["fines"] += loan[13]
        member_ids[branch_id][loan[1]] = True
    for branch_id in grouped:
        grouped[branch_id]["members"] = len(member_ids[branch_id])
    return grouped

def rank_member_summaries(summaries, limit):
    ranked = sorted(summaries, key=lambda row: (-row[10], -row[6], row[0]))
    return ranked[:limit]

def compute_totals(summaries, overdue_rows):
    total_fines = sum(row[8] for row in summaries)
    total_paid = sum(row[9] for row in summaries)
    outstanding = sum(row[10] for row in summaries)
    active_fines = sum(row[13] for row in overdue_rows)
    active_books = len(overdue_rows)
    return total_fines, total_paid, outstanding, active_fines, active_books

def render_report(branch_summary, top_members, overdue_rows, totals):
    lines = ["LIBRARY LENDING SUMMARY", f"AS_OF|{CURRENT_DAY}"]
    for branch_id in sorted(branch_summary):
        item = branch_summary[branch_id]
        lines.append(f"BRANCH|{branch_id}|{item['name']}|{item['region']}|{item['loans']}|{item['members']}|{item['fines']}")
    lines.append("TOP MEMBERS")
    for row in top_members:
        lines.append(f"MEMBER|{row[0]}|{row[1]}|{row[2]}|{row[3]}|{row[4]}|{row[5]}|{row[6]}|{row[7]}|{row[8]}|{row[9]}|{row[10]}|{row[11]}|{row[12]}|{row[13]}")
    lines.append("CURRENT OVERDUE")
    for loan in overdue_rows:
        lines.append(f"OVERDUE|{loan[0]}|{loan[1]}|{loan[2]}|{loan[4]}|{loan[5]}|{loan[6]}|{loan[7]}|{loan[9]}|{loan[10]}|{loan[12]}|{loan[13]}|{loan[14]}")
    lines.append("TOTALS|" + "|".join(str(value) for value in totals))
    return "\n".join(lines)

def audit_report(report):
    line_count = 0
    overdue_lines = 0
    branch_lines = 0
    checksum = 0
    for line_number, line in enumerate(report.splitlines(), 1):
        line_count += 1
        if line.startswith("OVERDUE|"):
            overdue_lines += 1
        elif line.startswith("BRANCH|"):
            branch_lines += 1
        for character in line:
            checksum = (checksum * 33 + ord(character) + line_number) % 1000000007
    return line_count, overdue_lines, branch_lines, checksum

def workload(scale):
    if type(scale) is not int or scale not in (1, 2, 3):
        raise ValueError("scale must be 1, 2, or 3")
    branches = make_branches()
    members = make_members(scale)
    books = make_books(scale)
    loans = make_loans(scale, len(members), len(books))
    payments = make_payments(scale, len(members))
    policy = build_fine_policy()
    member_index = index_members(members)
    enriched = enrich_loans(loans, books, member_index, policy)
    member_summaries = summarize_members(members, enriched)
    payment_data = aggregate_payments(payments)
    settled_summaries = apply_payments(member_summaries, payment_data)
    overdue_rows = select_current_overdue(enriched)
    branch_summary = group_overdue_by_branch(overdue_rows, branches)
    top_members = rank_member_summaries(settled_summaries, 15)
    totals = compute_totals(settled_summaries, overdue_rows)
    report = render_report(branch_summary, top_members, overdue_rows, totals)
    report_stats = audit_report(report)
    return (len(enriched), len(overdue_rows), totals[0], totals[1], totals[2], report_stats[0], report_stats[1], report_stats[2], report_stats[3])