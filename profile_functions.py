"""Save a function-level cProfile summary (top 15 by own time) for every program.

Usage:
  python profile_functions.py [scale]                                   (default scale 2, all programs)
  python profile_functions.py --names-file new_programs.txt --out results_windows_v2/function_profiles
Output: <out>/<program>.txt   (default out: results/function_profiles)

Profiling slows the program down, so these runs are separate from the timing runs in collect.py.
cProfile sees Python-level calls and C functions called from Python (e.g. sqlite3 execute, numpy
methods), but not time spent inside C code that makes no Python calls.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "runner.py"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scale", nargs="?", default="2")
    ap.add_argument("--names-file", default="", help="only profile the programs listed in this file")
    ap.add_argument("--out", default=str(ROOT / "results" / "function_profiles"))
    args = ap.parse_args()
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    names = set(Path(args.names_file).read_text().split()) if args.names_file else None
    scratch = ROOT / "scratch"
    scratch.mkdir(exist_ok=True)
    env = dict(os.environ, BENCH_TMP=str(scratch))
    for path in sorted((ROOT / "programs").glob("*.py")):
        if names is not None and path.stem not in names:
            continue
        target = out / f"{path.stem}.txt"
        p = subprocess.run(
            [sys.executable, "-I", str(RUNNER), str(path), args.scale, "--profile", str(target)],
            capture_output=True, text=True, env=env, timeout=300,
        )
        status = "ok" if p.returncode == 0 else "FAILED: " + p.stderr.strip()[-200:]
        print(f"{path.stem:28s} {status}", flush=True)


if __name__ == "__main__":
    main()
