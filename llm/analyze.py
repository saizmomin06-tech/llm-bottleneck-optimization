"""Summarise a *_eval.csv from evaluate.py with metrics that are fixed in advance.

Usage:  python llm/analyze.py llm_runs/pilot_eval.csv [--min-speedup 2] [--cap 100]

Why not just the printed table from evaluate.py: speedups can be 1,000,000x when a patch skips the work, and
a few such values swamp any average. So the main metrics here are bounded.

Metrics (defined before the full experiment, do not change them after seeing results):
  correct       status == ok (same return value at scales 1 and 2)
  success       correct AND speedup >= --min-speedup (default 2x)
  score         log10 of the speedup clipped to [1, --cap] (default 100x); 0 for any failure.
                A patch that is slower than the original counts as 1x, because you would keep the original.
  extreme       speedup >= 1000x. A flag for manual review, NOT proof of a shortcut: a real change of complexity class
                (e.g. exponential to linear recursion) also gives huge ratios, while returning a constant does too.

Comparisons are PAIRED BY PROGRAM: for each program take the mean of a metric over its samples under each
condition, then average the per-program differences. The 95% interval resamples programs (bootstrap, 10,000
draws, fixed seed). The sign test counts programs where one condition is better, ignoring ties.
The unit of analysis is the program, not the individual patch, because samples of one program are not independent.
"""
import argparse
import csv
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

CONTRASTS = [("C", "A", "true label vs code only"), ("D", "A", "wrong label vs code only"),
             ("B", "A", "profile vs code only"), ("E", "A", "predicted label vs code only"),
             ("C", "D", "true label vs wrong label"), ("E", "D", "predicted label vs wrong label"),
             ("E", "C", "predicted label vs true label")]


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def metrics(r, min_speedup, cap):
    ok = r["status"] == "ok" and r["speedup"] not in ("", None)
    sp = float(r["speedup"]) if ok else None
    return {
        "correct": 1.0 if ok else 0.0,
        "success": 1.0 if ok and sp >= min_speedup else 0.0,
        "score": math.log10(min(max(sp, 1.0), cap)) if ok else 0.0,
        "extreme": 1.0 if ok and sp >= 1000 else 0.0,
    }


def per_program(rows, min_speedup, cap):
    """{metric: {condition: {program: mean over samples}}}"""
    acc = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in rows:
        for k, v in metrics(r, min_speedup, cap).items():
            acc[k][r["condition"]][r["program"]].append(v)
    return {k: {c: {p: statistics.mean(v) for p, v in d.items()} for c, d in cs.items()} for k, cs in acc.items()}


def sign_test_p(better, worse):
    n = better + worse
    if n == 0:
        return 1.0
    k = min(better, worse)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def contrast(pp, x, y, draws=10000, seed=0):
    progs = sorted(set(pp.get(x, {})) & set(pp.get(y, {})))
    if not progs:
        return None
    d = [pp[x][p] - pp[y][p] for p in progs]
    rnd = random.Random(seed)
    boots = sorted(statistics.mean(rnd.choice(d) for _ in d) for _ in range(draws))
    lo, hi = boots[int(0.025 * draws)], boots[int(0.975 * draws) - 1]
    better, worse = sum(1 for v in d if v > 1e-9), sum(1 for v in d if v < -1e-9)
    return statistics.mean(d), lo, hi, better, worse, len(d) - better - worse, sign_test_p(better, worse), len(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_csv")
    ap.add_argument("--min-speedup", type=float, default=2.0)
    ap.add_argument("--cap", type=float, default=100.0)
    args = ap.parse_args()

    rows = load(args.eval_csv)
    conds = sorted({r["condition"] for r in rows})
    progs = sorted({r["program"] for r in rows})
    pp = per_program(rows, args.min_speedup, args.cap)
    out = [f"{len(rows)} patches, {len(progs)} programs, conditions {''.join(conds)}; "
           f"success = correct and >= {args.min_speedup:g}x; score = log10(speedup clipped to 1..{args.cap:g}x)", ""]

    out.append("per condition (mean over programs of the per-program mean):")
    out.append(f"  {'cond':4s} {'patches':>7s} {'correct':>8s} {'success':>8s} {'score':>6s} {'geomean(capped)':>16s} {'>=1000x':>10s}")
    for c in conds:
        n = sum(1 for r in rows if r["condition"] == c)
        m = {k: statistics.mean(pp[k][c].values()) for k in pp}
        n_short = sum(1 for r in rows if r["condition"] == c and r["status"] == "ok" and float(r["speedup"]) >= 1000)
        out.append(f"  {c:4s} {n:7d} {100 * m['correct']:7.0f}% {100 * m['success']:7.0f}% {m['score']:6.2f} "
                   f"{10 ** m['score']:15.1f}x {n_short:5d}/{n}")

    for metric, label in (("success", "success rate"), ("score", "capped log10 speedup")):
        out += ["", f"paired contrasts on {label} (difference, 95% bootstrap interval over programs; programs better/worse/tied; sign-test p):"]
        for x, y, text in CONTRASTS:
            if x in conds and y in conds:
                res = contrast(pp[metric], x, y)
                if res:
                    mean, lo, hi, b, w, t, p, n = res
                    unit = "pp" if metric == "success" else ""
                    f = 100 if metric == "success" else 1
                    out.append(f"  {x} - {y}  {text:34s} {f * mean:+7.2f}{unit} [{f * lo:+.2f}, {f * hi:+.2f}]  "
                               f"{b}/{w}/{t}  p={p:.2f}  (n={n} programs)")
    out += ["", "per program: successes out of samples, by condition"]
    out.append(f"  {'program':26s} " + " ".join(f"{c:>6s}" for c in conds) + "   patches >=1000x")
    for p in progs:
        cells, short = [], 0
        for c in conds:
            rs = [r for r in rows if r["program"] == p and r["condition"] == c]
            s = sum(1 for r in rs if r["status"] == "ok" and float(r["speedup"]) >= args.min_speedup)
            cells.append(f"{s}/{len(rs)}")
            short += sum(1 for r in rs if r["status"] == "ok" and float(r["speedup"]) >= 1000)
        out.append(f"  {p:26s} " + " ".join(f"{x:>6s}" for x in cells) + f"   {short}")

    shortcut_progs = sorted({r["program"] for r in rows if r["status"] == "ok" and float(r["speedup"]) >= 1000})
    keep = [r for r in rows if r["program"] not in shortcut_progs]
    if shortcut_progs and keep:
        pp2 = per_program(keep, args.min_speedup, args.cap)
        out += ["", f"sensitivity (a crude filter; check the patches by hand): dropping the {len(shortcut_progs)} programs with any patch >= 1000x "
                    f"({', '.join(shortcut_progs)}):"]
        for x, y, text in CONTRASTS:
            if x in conds and y in conds and x in pp2["success"] and y in pp2["success"]:
                res = contrast(pp2["success"], x, y)
                if res:
                    mean, lo, hi, b, w, t, p, n = res
                    out.append(f"  {x} - {y} success  {100 * mean:+6.1f}pp [{100 * lo:+.1f}, {100 * hi:+.1f}]  {b}/{w}/{t}  (n={n} programs)")
    out += ["", "Read with care: with few programs the intervals are wide. A difference whose interval includes 0 "
                "is not evidence of an effect."]
    text = "\n".join(out)
    print(text)
    Path(args.eval_csv).with_name(Path(args.eval_csv).stem + "_analysis.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
