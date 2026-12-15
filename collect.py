"""Run every program in programs/ at several scales and write profiles.csv + manifest.csv.

Usage:
  python collect.py                         # full run: scales 1 2 3, 1 warm-up + 3 repeats
  python collect.py --scales 1 3 --repeats 1 --warmup 0 --out results_pilot
"""
import argparse
import csv
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROGRAMS = ROOT / "programs"
RUNNER = ROOT / "runner.py"
SCRATCH = ROOT / "scratch"

# `label` is the intended cause of slowness. `resource_class` is the dominant resource the code
# mechanism uses, decided from reading the code (not from the measurements). They differ only
# for the db programs, which are CPU- or I/O-bound at the resource level.
RESOURCE_CLASS_OVERRIDE = {
    "db_unindexed_lookup": "cpu",
    "db_n_plus_one": "cpu",
    "db_commit_per_row": "io",
    "db_python_side_join": "cpu",
    "db_email_lookup": "cpu",   # in-memory sqlite, full scans: decided from the code
    "db_order_report": "cpu",
}


def load_meta(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.META


def run_once(path, scale, timeout):
    env = dict(os.environ, BENCH_TMP=str(SCRATCH))
    p = subprocess.run(
        [sys.executable, "-I", str(RUNNER), str(path), str(scale)],
        capture_output=True, text=True, timeout=timeout, env=env,
    )
    if p.returncode != 0:
        raise RuntimeError(f"{path.name} scale={scale} failed: {p.stderr.strip()[-400:]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scales", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--names-file", default="", help="file with program names (one per line) to run")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    out_dir = ROOT / args.out
    out_dir.mkdir(exist_ok=True)
    SCRATCH.mkdir(exist_ok=True)

    names = set(Path(args.names_file).read_text().split()) if args.names_file else None
    extra = ROOT / "resource_class_new.json"  # written by add_programs.py for new db programs
    if extra.exists():
        RESOURCE_CLASS_OVERRIDE.update(json.loads(extra.read_text()))

    # Results are written after every run, so an interrupted run is never lost. Running the same
    # command again resumes where it stopped (finished program/scale/repeat combinations are skipped).
    prof_path = out_dir / "profiles.csv"
    man_path = out_dir / "manifest.csv"
    fail_path = out_dir / "failures.txt"
    done = set()
    fieldnames = None
    if prof_path.exists():
        with open(prof_path, newline="") as f:
            rd = csv.DictReader(f)
            fieldnames = rd.fieldnames
            for r in rd:
                done.add((r["program"], int(r["scale"]), int(r["rep"])))
    manifest = {}
    if man_path.exists():
        with open(man_path, newline="") as f:
            for r in csv.DictReader(f):
                manifest[r["program"]] = r

    def save_manifest():
        if manifest:
            rows_ = list(manifest.values())
            with open(man_path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows_[0].keys()))
                w.writeheader()
                w.writerows(rows_)

    def attempt(path, scale):
        """Run once; retry one time on timeout or error. Returns metrics or None."""
        for tries in (1, 2):
            try:
                return run_once(path, scale, args.timeout)
            except (subprocess.TimeoutExpired, RuntimeError) as e:
                msg = f"{path.stem} scale={scale} attempt {tries}: {type(e).__name__}: {str(e)[:200]}"
                print("WARNING " + msg, flush=True)
                with open(fail_path, "a") as f:
                    f.write(msg + "\n")
        return None

    t_start = time.time()
    n_new = 0
    for path in sorted(PROGRAMS.glob("*.py")):
        if args.only and args.only not in path.stem:
            continue
        if names is not None and path.stem not in names:
            continue
        meta = dict(load_meta(path))
        meta["resource_class"] = RESOURCE_CLASS_OVERRIDE.get(path.stem, meta["label"])
        manifest.setdefault(path.stem, {"program": path.stem, **meta})
        save_manifest()
        for scale in args.scales:
            todo = [rep for rep in range(args.repeats) if (path.stem, scale, rep) not in done]
            if not todo:
                continue
            ok = True
            for _ in range(args.warmup):
                if attempt(path, scale) is None:
                    ok = False
                    break
            if not ok:
                print(f"SKIPPED {path.stem} scale={scale} (see failures.txt)", flush=True)
                continue
            for rep in todo:
                m = attempt(path, scale)
                if m is None:
                    print(f"SKIPPED {path.stem} scale={scale} rep={rep} (see failures.txt)", flush=True)
                    continue
                row = {"program": path.stem, "label": meta["label"],
                       "resource_class": meta["resource_class"],
                       "difficulty": meta["difficulty"], "scale": scale, "rep": rep, **m}
                new_file = not prof_path.exists() or fieldnames is None
                if fieldnames is None:
                    fieldnames = list(row.keys())
                with open(prof_path, "a", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fieldnames)
                    if new_file:
                        w.writeheader()
                    w.writerow(row)
                done.add((path.stem, scale, rep))
                n_new += 1
                print(f"{path.stem:28s} scale={scale} rep={rep} wall={m['wall_s']:.2f}s "
                      f"cpu={m['cpu_util']:.2f} rss={m['peak_rss_mb']:.0f}MB", flush=True)

    save_manifest()
    print(f"done: {n_new} new runs ({len(done)} total) from {len(manifest)} programs in "
          f"{time.time() - t_start:.0f}s -> {out_dir}")
    if fail_path.exists():
        print(f"NOTE: some runs failed; see {fail_path} and tell Claude the program names")


if __name__ == "__main__":
    main()
