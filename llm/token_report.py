"""Does knowing the bottleneck change how many tokens the model uses?

Usage:  python llm/token_report.py llm_runs/pilot.jsonl [--eval llm_runs/pilot_eval.csv]

Reads the usage numbers already saved with every reply (no new API calls). Reports, per condition:
  prompt tokens      what we send. Differs BY DESIGN: B adds the profile (hundreds of tokens), C/D/E one sentence.
  completion tokens  what the model writes, INCLUDING its hidden reasoning. This is the measure of model effort.
  reasoning tokens   the reasoning part of completion tokens, if the API reports it separately.
  total tokens       prompt + completion, i.e. what counts against the daily limit and what a paid API charges.
  latency            seconds per call.
Comparisons are paired by program (mean over a program's samples, then differences across programs, with a
bootstrap interval over programs), the same as llm/analyze.py. A negative difference means FEWER tokens.
With --eval it also reports tokens per successful patch (success = correct and speedup >= 2x), the cost of
getting one useful result, which is the number that matters if a hint is meant to save effort.
"""
import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

from analyze import contrast

PAIRS = [("C", "A"), ("D", "A"), ("B", "A"), ("E", "A"), ("C", "D"), ("E", "D")]


def get(r, key):
    u = r.get("usage") or {}
    if key == "reasoning":
        return (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    return {"prompt": u.get("prompt_tokens"), "completion": u.get("completion_tokens"),
            "total": u.get("total_tokens"), "latency": r.get("latency_s")}[key]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--eval", default="")
    ap.add_argument("--min-speedup", type=float, default=2.0)
    args = ap.parse_args()

    recs = [json.loads(l) for l in Path(args.jsonl).read_text(encoding="utf-8").splitlines() if l.strip()]
    recs = [r for r in recs if r.get("reply") is not None]
    conds = sorted({r["condition"] for r in recs})
    metrics = ["prompt", "completion", "reasoning", "total", "latency"]
    have = {m: any(get(r, m) is not None for r in recs) for m in metrics}

    # per metric, condition, program -> mean over samples
    pp = {m: defaultdict(lambda: defaultdict(list)) for m in metrics}
    for r in recs:
        for m in metrics:
            v = get(r, m)
            if v is not None:
                pp[m][r["condition"]][r["program"]].append(float(v))
    pp = {m: {c: {p: statistics.mean(v) for p, v in d.items()} for c, d in cs.items()} for m, cs in pp.items()}

    out = [f"{len(recs)} replies, {len({r['program'] for r in recs})} programs, conditions {''.join(conds)}", ""]
    out.append(f"{'cond':4s} " + " ".join(f"{m:>11s}" for m in metrics if have[m]))
    for c in conds:
        cells = [f"{statistics.mean(pp[m][c].values()):11.0f}" if m != "latency" else
                 f"{statistics.mean(pp[m][c].values()):10.1f}s" for m in metrics if have[m] and c in pp[m]]
        out.append(f"{c:4s} " + " ".join(cells))
    out.append("(mean over programs of the per-program mean)")

    for m in ("completion", "total"):
        if not have[m]:
            continue
        out += ["", f"paired contrasts on {m} tokens (difference, 95% bootstrap interval over programs; "
                    "programs more/fewer/tied):"]
        for x, y in PAIRS:
            if x in conds and y in conds:
                res = contrast(pp[m], x, y)
                if res:
                    mean, lo, hi, more, fewer, tied, _, n = res
                    out.append(f"  {x} - {y}  {mean:+8.0f} [{lo:+.0f}, {hi:+.0f}]   {more}/{fewer}/{tied}  (n={n} programs)")

    if args.eval:
        with open(args.eval, newline="", encoding="utf-8") as f:
            ev = {(r["program"], r["condition"], int(r["sample"])): r for r in csv.DictReader(f)}
        out += ["", f"tokens per successful patch (success = correct and >= {args.min_speedup:g}x):"]
        out.append(f"  {'cond':4s} {'successes':>9s} {'completion/success':>19s} {'total/success':>14s}")
        for c in conds:
            rs = [r for r in recs if r["condition"] == c]
            succ = 0
            for r in rs:
                e = ev.get((r["program"], c, r["sample"]))
                if e and e["status"] == "ok" and float(e["speedup"]) >= args.min_speedup:
                    succ += 1
            comp = sum(get(r, "completion") or 0 for r in rs)
            tot = sum(get(r, "total") or 0 for r in rs)
            if succ:
                out.append(f"  {c:4s} {succ:5d}/{len(rs):<3d} {comp / succ:19.0f} {tot / succ:14.0f}")
            else:
                out.append(f"  {c:4s} {succ:5d}/{len(rs):<3d} {'n/a':>19s} {'n/a':>14s}")
        out.append("  (a hint that raises success cheaply lowers these numbers; one that only adds prompt text raises them)")

    out += ["", "Notes: prompt tokens differ by design, so judge model effort by completion tokens. Output length "
                "varies a lot between samples at temperature 0.7; small differences with intervals that include 0 "
                "mean no detectable effect."]
    text = "\n".join(out)
    print(text)
    Path(args.jsonl).with_name(Path(args.jsonl).stem + "_tokens.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
