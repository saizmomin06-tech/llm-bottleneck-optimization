"""Builds product recommendations by collecting metadata, comparing products, and ranking results."""
import hashlib
import time
from collections import defaultdict

META = {"label": "mixed", "difficulty": "subtle", "cause": "Product metadata requests are processed sequentially and recommendation ranking performs repeated expensive similarity calculations across product combinations."}


def create_product_categories():
    return [
        "electronics",
        "books",
        "home",
        "sports",
        "garden",
        "office",
        "travel",
        "fitness",
    ]


def create_product_ids(scale):
    products = []
    for index in range(150 * scale):
        products.append(f"product_{index + 1}")
    return products


def remote_product_lookup(product_id):
    time.sleep(0.016)

    digest = hashlib.sha256(
        product_id.encode()
    ).hexdigest()

    features = []
    for index in range(256):
        position = (index * 2) % len(digest)
        features.append(
            int(digest[position:position + 2], 16)
        )

    return {
        "id": product_id,
        "category": int(digest[:2], 16) % 8,
        "price": int(digest[2:10], 16) % 100000,
        "features": features,
    }


def fetch_product_metadata(product_ids):
    products = []

    for product_id in product_ids:
        products.append(
            remote_product_lookup(product_id)
        )

    return products


def validate_product(product):
    return (
        len(product["features"]) == 256
        and product["price"] >= 0
        and product["id"].startswith("product_")
    )


def filter_products(products):
    valid = []

    for product in products:
        if validate_product(product):
            valid.append(product)

    return valid


def normalize_features(product):
    normalized = []

    for value in product["features"]:
        normalized.append(
            value / 255.0
        )

    return normalized


def prepare_vectors(products):
    vectors = []

    for product in products:
        vectors.append(
            {
                "id": product["id"],
                "category": product["category"],
                "price": product["price"] / 100000.0,
                "features": normalize_features(product),
            }
        )

    return vectors


def feature_distance(first, second):
    total = 0.0

    for index in range(len(first)):
        difference = first[index] - second[index]
        total += difference * difference

    return total


def weighted_feature_score(first, second):
    score = 0.0

    for index in range(len(first)):
        weight = ((index % 7) + 1) / 7.0
        difference = abs(first[index] - second[index])
        score += weight * (1.0 - difference)

    return score


def category_similarity(first, second):
    if first["category"] == second["category"]:
        return 1.0

    return 0.25


def repeated_similarity_passes(first, second):
    distance = feature_distance(
        first["features"],
        second["features"]
    )

    weighted = weighted_feature_score(
        first["features"],
        second["features"]
    )

    category = category_similarity(
        first,
        second
    )

    score = 0.0

    for repeat in range(12):
        adjustment = (
            weighted
            * category
            / (1.0 + distance + repeat)
        )
        score += adjustment

    return score


def compare_product_pairs(vectors):
    relationships = defaultdict(list)

    for first_index in range(len(vectors)):
        first = vectors[first_index]

        for second_index in range(len(vectors)):
            if first_index == second_index:
                continue

            second = vectors[second_index]

            score = repeated_similarity_passes(
                first,
                second
            )

            relationships[first["id"]].append(
                (
                    second["id"],
                    score
                )
            )

    return relationships


def sort_recommendations(relationships):
    ranked = {}

    for product_id in sorted(relationships):
        values = relationships[product_id]

        values.sort(
            key=lambda item: (
                -item[1],
                item[0]
            )
        )

        ranked[product_id] = values[:15]

    return ranked


def group_by_category(products):
    groups = {}

    for product in products:
        category = product["category"]

        if category not in groups:
            groups[category] = 0

        groups[category] += 1

    return groups


def summarize_rankings(rankings):
    count = 0
    score_total = 0

    for product_id in sorted(rankings):
        for item in rankings[product_id]:
            count += 1
            score_total += int(
                item[1] * 100000
            )

    return (
        count,
        score_total
    )


def build_output(summary, groups):
    records = []

    for category in sorted(groups):
        records.append(
            (
                category,
                groups[category]
            )
        )

    records.append(
        (
            "recommendations",
            summary[0]
        )
    )

    records.append(
        (
            "score",
            summary[1]
        )
    )

    return records


def calculate_checksum(records):
    value = 0

    for record in records:
        text = (
            str(record[0])
            + ":"
            + str(record[1])
        )

        for character in text:
            value = (
                value * 31
                + ord(character)
            ) % 1000000007

    return value


def workload(scale):
    if type(scale) is not int or scale not in (1, 2, 3):
        raise ValueError("scale must be 1, 2, or 3")

    categories = create_product_categories()

    product_ids = create_product_ids(scale)

    products = fetch_product_metadata(
        product_ids
    )

    products = filter_products(
        products
    )

    vectors = prepare_vectors(
        products
    )

    relationships = compare_product_pairs(
        vectors
    )

    rankings = sort_recommendations(
        relationships
    )

    groups = group_by_category(
        products
    )

    summary = summarize_rankings(
        rankings
    )

    records = build_output(
        summary,
        groups
    )

    checksum = calculate_checksum(
        records
    )

    return (
        len(categories),
        len(products),
        len(rankings),
        summary[0],
        summary[1],
        checksum,
    )