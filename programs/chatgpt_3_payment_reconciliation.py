"""Reconciles payment transactions from remote services and publishes a settlement summary."""
import hashlib
import json
import os
import tempfile
import time
from collections import defaultdict

META = {"label": "io", "difficulty": "subtle", "cause": "Independent transaction requests are processed sequentially and settlement records are durably written one small entry at a time."}


def create_accounts(scale):
    accounts = []
    for index in range(400 * scale):
        accounts.append({
            "id": index + 1,
            "region": ["north", "south", "east", "west"][index % 4],
            "status": "active" if index % 9 else "review"
        })
    return accounts


def create_service_names():
    return ["gateway_a", "gateway_b", "gateway_c"]


def generate_request_ids(scale):
    values = []
    for index in range(60 * scale):
        values.append(f"request_{index + 1}")
    return values


def remote_transaction_call(service, request_id):
    time.sleep(0.004)
    value = hashlib.sha256(
        f"{service}:{request_id}".encode()
    ).hexdigest()
    amount = int(value[:6], 16) % 9000 + 100
    account_id = int(value[6:10], 16) % 400 + 1
    status = ["approved", "pending", "rejected"][int(value[10], 16) % 3]
    return {
        "service": service,
        "request": request_id,
        "account": account_id,
        "amount": amount,
        "status": status
    }


def collect_service_transactions(services, request_ids):
    transactions = []
    for service in services:
        for request_id in request_ids:
            transactions.append(
                remote_transaction_call(service, request_id)
            )
    return transactions


def validate_transaction(transaction):
    required = (
        transaction["service"],
        transaction["request"],
        transaction["account"],
        transaction["amount"]
    )
    return all(item is not None for item in required)


def filter_transactions(transactions):
    accepted = []
    rejected = []
    for transaction in transactions:
        if validate_transaction(transaction):
            accepted.append(transaction)
        else:
            rejected.append(transaction)
    return accepted, rejected


def calculate_adjustment(transaction):
    if transaction["status"] == "approved":
        return transaction["amount"]
    if transaction["status"] == "pending":
        return transaction["amount"] // 2
    return 0


def enrich_transactions(transactions, accounts):
    account_map = {}
    for account in accounts:
        account_map[account["id"]] = account

    enriched = []
    for transaction in transactions:
        account = account_map[transaction["account"]]
        enriched.append({
            "service": transaction["service"],
            "request": transaction["request"],
            "account": transaction["account"],
            "region": account["region"],
            "status": transaction["status"],
            "gross": transaction["amount"],
            "settled": calculate_adjustment(transaction)
        })
    return enriched


def group_by_account(transactions):
    grouped = defaultdict(list)
    for transaction in transactions:
        grouped[transaction["account"]].append(transaction)
    return grouped


def calculate_summary(grouped):
    summary = {}
    for account_id in sorted(grouped):
        records = grouped[account_id]
        gross = 0
        settled = 0
        approved = 0
        for record in records:
            gross += record["gross"]
            settled += record["settled"]
            if record["status"] == "approved":
                approved += 1
        summary[account_id] = {
            "gross": gross,
            "settled": settled,
            "approved": approved,
            "count": len(records)
        }
    return summary


def create_output_records(summary):
    records = []
    for account_id in sorted(summary):
        item = summary[account_id]
        records.append(
            {
                "account": account_id,
                "gross": item["gross"],
                "settled": item["settled"],
                "approved": item["approved"],
                "count": item["count"]
            }
        )
    return records


def write_stage_file(directory, records):
    paths = []
    for index, record in enumerate(records):
        path = os.path.join(directory, f"stage_{index}.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True))
            handle.flush()
            os.fsync(handle.fileno())
        paths.append(path)
    return paths


def read_stage_file(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.loads(handle.read())


def publish_summary(paths):
    total_accounts = 0
    total_settled = 0
    checksum = 0

    for path in paths:
        record = read_stage_file(path)
        total_accounts += 1
        total_settled += record["settled"]
        encoded = json.dumps(record, sort_keys=True)
        for character in encoded:
            checksum = (
                checksum * 31 + ord(character)
            ) % 1000000007

    return total_accounts, total_settled, checksum


def format_result(summary):
    return (
        summary[0],
        summary[1],
        summary[2]
    )


def workload(scale):
    if type(scale) is not int or scale not in (1, 2, 3):
        raise ValueError("scale must be 1, 2, or 3")

    accounts = create_accounts(scale)
    services = create_service_names()
    request_ids = generate_request_ids(scale)

    transactions = collect_service_transactions(
        services,
        request_ids
    )

    valid, invalid = filter_transactions(transactions)
    enriched = enrich_transactions(valid, accounts)
    grouped = group_by_account(enriched)
    summary = calculate_summary(grouped)
    records = create_output_records(summary)

    with tempfile.TemporaryDirectory(
        dir=os.environ.get("BENCH_TMP")
    ) as directory:
        paths = write_stage_file(directory, records)
        published = publish_summary(paths)

    return format_result(published)