"""Merge two results folders (e.g. results_windows and results_windows_new) into one.

Usage:  python merge_results.py results_windows results_windows_new --out results_windows_all

Concatenates profiles.csv and manifest.csv (a program in both folders is taken from the first) and copies
function_profiles/. Both folders must come from the same machine.
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def merge(name, key, dirs, out):
    fields, rows, seen = None, [], set()
    for d in dirs:
        f, rs = read(Path(d) / name)
        if fields is None:
            fields = f
        elif set(f) != set(fields):
            sys.exit(f"{d}/{name}: columns differ from the first folder")
        for r in rs:
            k = key(r)
            if k in seen:
                continue
            seen.add(k)
            rows.append(r)
    with open(Path(out) / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man = merge("manifest.csv", lambda r: r["program"], a.dirs, out)
    # a program present in the first folder wins in profiles.csv too
    first_progs = {}
    for d in a.dirs:
        _, rs = read(Path(d) / "profiles.csv")
        for r in rs:
            first_progs.setdefault(r["program"], d)
    fields, rows = None, []
    for d in a.dirs:
        f, rs = read(Path(d) / "profiles.csv")
        fields = fields or f
        rows += [r for r in rs if first_progs[r["program"]] == d]
    with open(out / "profiles.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    fp = out / "function_profiles"
    fp.mkdir(exist_ok=True)
    for d in a.dirs:
        src = Path(d) / "function_profiles"
        if src.exists():
            for p in src.glob("*.txt"):
                if not (fp / p.name).exists():
                    shutil.copy(p, fp / p.name)
    print(f"{len(man)} programs, {len(rows)} profile rows -> {out}")


if __name__ == "__main__":
    main()
