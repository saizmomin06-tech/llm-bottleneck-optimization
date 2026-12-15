"""Processes satellite image tiles by generating, normalizing, combining, and summarizing raster data."""
import random
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "Tile processing creates oversized intermediate arrays and repeatedly copies large raster buffers during normalization and mosaic construction."}

def create_sensor_config():
    return {
        "bands": 8,
        "height": 320,
        "width": 320,
        "regions": ["north", "east", "south", "west"]
    }

def generate_tile_ids(scale):
    ids = []
    for index in range(12 * scale):
        ids.append(f"TILE_{index:04d}")
    return ids

def generate_raw_tile(tile_id, config):
    seed = sum(ord(ch) for ch in tile_id)
    rng = np.random.default_rng(seed)
    height = config["height"]
    width = config["width"]
    bands = config["bands"]
    data = rng.integers(0, 5000, size=(bands, height, width), dtype=np.int16)
    return data

def add_sensor_noise(tile, tile_id):
    seed = sum(ord(ch) * 3 for ch in tile_id)
    rng = np.random.default_rng(seed)
    noise = rng.integers(-5, 6, size=tile.shape, dtype=np.int16)
    return tile + noise

def validate_tile(tile):
    minimum = int(np.min(tile))
    maximum = int(np.max(tile))
    valid = minimum >= -100 and maximum <= 5100
    return valid, minimum, maximum

def normalize_band(band):
    low = np.min(band)
    high = np.max(band)
    copied = band.copy()
    if high == low:
        return copied.astype(np.float64)
    return ((copied - low) / (high - low)).astype(np.float64)

def normalize_tile(tile):
    normalized = []
    for index in range(tile.shape[0]):
        normalized.append(normalize_band(tile[index]))
    return np.array(normalized)

def calculate_tile_statistics(tile):
    values = []
    for band_index in range(tile.shape[0]):
        band = tile[band_index]
        values.append(
            (
                band_index,
                float(np.mean(band)),
                float(np.std(band)),
                float(np.min(band)),
                float(np.max(band)),
            )
        )
    return values

def assign_region(tile_id):
    number = int(tile_id.split("_")[1])
    regions = ["north", "east", "south", "west"]
    return regions[number % len(regions)]

def collect_region_tiles(tile_records):
    grouped = {}
    for record in tile_records:
        region = record["region"]
        if region not in grouped:
            grouped[region] = []
        grouped[region].append(record["data"])
    return grouped

def tile_rows(tiles):
    return tiles[0].shape[0]

def build_mosaic(region_tiles):
    mosaics = {}
    for region, tiles in region_tiles.items():
        combined = np.empty((tile_rows(tiles), 0), dtype=np.float64)
        for tile in tiles:
            flattened = tile.reshape(tile.shape[0], -1)
            combined = np.concatenate((combined, flattened), axis=1)
        mosaics[region] = combined
    return mosaics

def compute_mosaic_summary(mosaics):
    summary = {}
    for region in sorted(mosaics.keys()):
        mosaic = mosaics[region]
        summary[region] = (
            mosaic.shape[0],
            mosaic.shape[1],
            float(np.mean(mosaic)),
            float(np.std(mosaic)),
        )
    return summary

def compare_statistics(tile_stats):
    count = 0
    total = 0.0
    for stats in tile_stats:
        for item in stats:
            total += item[1] + item[2]
            count += 1
    return count, total

def format_summary(summary, validation_count, stat_count):
    lines = []
    for region in sorted(summary):
        item = summary[region]
        lines.append(
            f"{region}:{item[0]}:{item[1]}:{item[2]:.5f}:{item[3]:.5f}"
        )
    lines.append(f"VALID:{validation_count}")
    lines.append(f"STATS:{stat_count}")
    return "|".join(lines)

def checksum_text(text):
    value = 0
    for char in text:
        value = (value * 37 + ord(char)) % 1000000007
    return value

def workload(scale):
    if type(scale) is not int or scale not in (1, 2, 3):
        raise ValueError("scale must be 1, 2, or 3")

    config = create_sensor_config()
    tile_ids = generate_tile_ids(scale)

    tile_records = []
    all_statistics = []
    validation_count = 0

    for tile_id in tile_ids:
        raw = generate_raw_tile(tile_id, config)
        noisy = add_sensor_noise(raw, tile_id)
        valid, _, _ = validate_tile(noisy)

        if valid:
            validation_count += 1

        normalized = normalize_tile(noisy)
        stats = calculate_tile_statistics(normalized)
        all_statistics.append(stats)

        tile_records.append(
            {
                "id": tile_id,
                "region": assign_region(tile_id),
                "data": normalized,
            }
        )

    grouped = collect_region_tiles(tile_records)
    mosaics = build_mosaic(grouped)
    summary = compute_mosaic_summary(mosaics)
    stat_count, stat_total = compare_statistics(all_statistics)
    output = format_summary(summary, validation_count, stat_count)

    return (
        len(tile_records),
        validation_count,
        len(mosaics),
        stat_count,
        round(stat_total, 5),
        checksum_text(output),
    )