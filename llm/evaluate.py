"""Check and time every patch in a pilot JSONL file against the original program.

Usage:  python llm/evaluate.py llm_runs/pilot.jsonl [--repeats 5] [--max N]

For each reply: extract the code, scan it for blocked calls, check it returns exactly the same value as
the original at scales 1, 2 and 3, then time original and patch alternately at scale 2.
Results go to <input>_eval.csv (resumable) and a summary table is printed.

SAFETY: this runs model-written code on your machine. The scan below blocks the obvious dangerous calls
(subprocess, os.system, file deletion, eval, exec), but it is a guard against accidents, not a sandbox.
Run it on a laptop with nothing important exposed, or inside Docker for stronger isolation.
"""
import argparse
import ast
import csv
import json
import math
import os
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVAL_RUNNER = HERE / "eval_runner.py"
CHECK_SCALES = (1, 2, 3)  # correctness is checked at all three scales (catches hard-coded answers); timing uses scale 2

try:
    from scipy.stats import mannwhitneyu
except ImportError:
    mannwhitneyu = None

BLOCKED_MODULES = {"subprocess", "multiprocessing", "shutil", "ctypes", "importlib"}
BLOCKED_OS = {"system", "popen", "remove", "unlink", "rmdir", "removedirs", "kill", "killpg", "fork",
              "forkpty", "execv", "execve", "execl", "execle", "execlp", "execlpe", "execvp", "execvpe",
              "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe",
              "startfile"}
BLOCKED_NAMES = {"eval", "exec", "__import__"}
FIELDS = ["program", "condition", "sample", "status", "detail", "speedup", "p_value", "optimized",
          "orig_median_s", "cand_median_s"]


class RunError(Exception):
    pass


def extract_code(reply):
    blocks = re.findall(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", reply or "", re.S)
    blocks = [b for b in blocks if "def workload" in b]
    return max(blocks, key=len) if blocks else None


def unsafe_reason(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in BLOCKED_MODULES:
                    return f"imports {a.name}"
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            if mod in BLOCKED_MODULES:
                return f"imports from {node.module}"
            if mod == "os" and any(a.name in BLOCKED_OS for a in node.names):
                return "imports a blocked os function"
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in BLOCKED_NAMES:
                return f"calls {f.id}()"
            if (isinstance(f, ast.Attribute) and f.attr in BLOCKED_OS
                    and isinstance(f.value, ast.Name) and f.value.id == "os"):
                return f"calls os.{f.attr}()"
    return None


def run(path, scale, timeout, env, cwd, guards=False):
    cmd = [sys.executable, "-I", str(EVAL_RUNNER), str(path), str(scale)] + (["--guards"] if guards else [])
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, cwd=cwd)
    if p.returncode != 0:
        err = p.stderr.strip()
        # report the FIRST error line (the root cause), not the last one: on Windows a failed run can end with a
        # misleading "cannot remove temp directory" error from cleanup
        m = re.search(r"^(\w*(?:Error|Exception)\b.*)$", err, re.M)
        raise RunError((m.group(1) if m else err)[-300:])
    return json.loads(p.stdout.strip().splitlines()[-1])


def guard_problem(orig, cand):
    """The patch must still do the file, fsync, SQLite and sleep work the original does (it may batch it)."""
    if orig["file_opens"] and not cand["file_opens"]:
        return "does not touch any file"
    if orig["fsyncs"] and not cand["fsyncs"]:
        return "never calls fsync"
    if orig["sqlite_exec"] and not cand["sqlite_exec"]:
        return "does not use SQLite"
    if orig["sleeps"]:
        if cand["sleeps"] < orig["sleeps"]:
            return f"fewer sleeps ({cand['sleeps']} vs {orig['sleeps']})"
        if cand["min_sleep_s"] < 0.999 * orig["min_sleep_s"]:
            return "shortened a sleep"
    return None


def evaluate_record(rec, env, cache, repeats, min_speedup, tmp):
    row = {k: "" for k in FIELDS}
    row.update(program=rec["program"], condition=rec["condition"], sample=rec["sample"], optimized=0)

    def fail(status, detail=""):
        row["status"], row["detail"] = status, str(detail).replace("\n", " ")[:200]
        return row

    code = extract_code(rec.get("reply", ""))
    if code is None:
        return fail("no_code")
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return fail("syntax_error", e)
    if not any(isinstance(n, ast.FunctionDef) and n.name == "workload" for n in tree.body):
        return fail("no_workload")
    why = unsafe_reason(tree)
    if why:
        return fail("blocked", why)

    cand = Path(tmp) / "candidate.py"
    cand.write_text(code, encoding="utf-8")
    orig = ROOT / "programs" / f"{rec['program']}.py"
    try:
        for scale in CHECK_SCALES:
            if (rec["program"], scale) not in cache:
                cache[(rec["program"], scale)] = run(orig, scale, 180, env, tmp)
        limit = max(20.0, 8 * cache[(rec["program"], 2)]["wall_s"])
        for scale in CHECK_SCALES:
            c = run(cand, scale, limit, env, tmp)
            if c["digest"] != cache[(rec["program"], scale)]["digest"]:
                return fail("wrong_output", f"scale {scale}")
        if (rec["program"], "guards") not in cache:
            cache[(rec["program"], "guards")] = run(orig, 1, 180, env, tmp, guards=True)
        why = guard_problem(cache[(rec["program"], "guards")], run(cand, 1, limit, env, tmp, guards=True))
        if why:
            return fail("skipped_work", why)
        run(orig, 2, 180, env, tmp)
        run(cand, 2, limit, env, tmp)
        o_times, c_times = [], []
        for _ in range(repeats):
            o_times.append(run(orig, 2, 180, env, tmp)["wall_s"])
            c_times.append(run(cand, 2, limit, env, tmp)["wall_s"])
    except subprocess.TimeoutExpired:
        return fail("timeout")
    except RunError as e:
        return fail("crash", e)

    o_med, c_med = statistics.median(o_times), statistics.median(c_times)
    speedup = o_med / c_med if c_med > 0 else float("inf")
    p = None
    if mannwhitneyu is not None and len(o_times) >= 3:
        p = float(mannwhitneyu(o_times, c_times, alternative="greater").pvalue)
    row.update(status="ok", speedup=f"{speedup:.3f}", p_value="" if p is None else f"{p:.4f}",
               orig_median_s=f"{o_med:.4f}", cand_median_s=f"{c_med:.4f}",
               optimized=int(speedup >= min_speedup and ((p < 0.05) if p is not None
                                                          else (max(c_times) < min(o_times)))))
    return row


def summarize(rows):
    by = {}
    for r in rows:
        by.setdefault(r["condition"], []).append(r)
    print("\ncond  n   valid%  optimized%  median speedup (valid)  geomean speedup (failures count as 1.0)")
    for c in sorted(by):
        rs = by[c]
        ok = [float(r["speedup"]) for r in rs if r["status"] == "ok"]
        opt = sum(int(r["optimized"]) for r in rs)
        allsp = [float(r["speedup"]) if r["status"] == "ok" else 1.0 for r in rs]
        gm = math.exp(sum(math.log(max(x, 1e-9)) for x in allsp) / len(allsp))
        med = f"{statistics.median(ok):.2f}x" if ok else "n/a"
        print(f"{c:4s} {len(rs):3d}  {100 * len(ok) / len(rs):5.0f}%  {100 * opt / len(rs):8.0f}%  {med:>20s}  {gm:>24.2f}x")
    statuses = {}
    for r in rows:
        statuses[r["status"]] = statuses.get(r["status"], 0) + 1
    print("statuses:", ", ".join(f"{k}={v}" for k, v in sorted(statuses.items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--min-speedup", type=float, default=1.10)
    ap.add_argument("--max", type=int, default=0, help="evaluate at most this many new replies")
    args = ap.parse_args()
    if args.repeats < 4:
        sys.exit("--repeats must be at least 4: with 3 repeats the significance test can never reach p < 0.05.")

    src = Path(args.jsonl)
    out = src.with_name(src.stem + "_eval.csv")
    recs = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    recs = [r for r in recs if r.get("reply") is not None]
    done = set()
    if out.exists():
        with open(out, newline="", encoding="utf-8") as f:
            done = {(r["program"], r["condition"], int(r["sample"])) for r in csv.DictReader(f)}
    todo = [r for r in recs if (r["program"], r["condition"], r["sample"]) not in done]
    if args.max:
        todo = todo[: args.max]
    print(f"{len(recs)} replies, {len(done)} already evaluated, {len(todo)} to evaluate"
          + ("" if mannwhitneyu else " (scipy not installed: significance test skipped)"))

    scratch = ROOT / "scratch"
    scratch.mkdir(exist_ok=True)
    env = dict(os.environ, BENCH_TMP=str(scratch))
    cache = {}
    new_file = not out.exists()
    with open(out, "a", newline="", encoding="utf-8") as f, tempfile.TemporaryDirectory() as tmp:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for i, rec in enumerate(todo, 1):
            row = evaluate_record(rec, env, cache, args.repeats, args.min_speedup, tmp)
            w.writerow(row)
            f.flush()
            print(f"[{i}/{len(todo)}] {row['program']} {row['condition']} s{row['sample']}: {row['status']}"
                  + (f" speedup={row['speedup']}x" if row["status"] == "ok" else f" {row['detail']}"), flush=True)
    with open(out, newline="", encoding="utf-8") as f:
        summarize(list(csv.DictReader(f)))
    print(f"\nresults: {out}")


if __name__ == "__main__":
    main()
