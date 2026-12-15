"""Ask the LLM to optimize programs under conditions A to E and log every reply.

Examples:
  python llm/pilot.py --dry-run                 # write the prompts to disk and estimate tokens, no API calls
  python llm/pilot.py --max-calls 12            # first small batch
  python llm/pilot.py                           # the full pilot (resumes where it stopped)

Every call is appended to a JSONL file as soon as it finishes. Re-running skips finished calls, and if
the daily limit is hit the script stops cleanly: run the same command again tomorrow.
"""
import argparse
import datetime
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prompts  # noqa: E402
from groq_client import DailyLimit, GroqClient  # noqa: E402

ROOT = prompts.ROOT
PILOT = ["cpu_fib_recursive", "cpu_quadratic_dedupe", "cpu_regex_backtracking", "mem_copy_churn",
         "mem_column_stride", "io_fsync_writes", "io_simulated_network", "db_unindexed_lookup",
         "db_n_plus_one", "mixed_io_then_cpu"]


PILOT_V2 = ["cpu_pair_filter", "cpu_edit_distance", "cpu_log_validation", "mem_int_pipeline",
            "mem_strided_passes", "io_fsync_log", "io_paged_feeds", "db_email_lookup", "db_order_report",
            "mixed_log_then_hash"]


def done_keys(path):
    keys = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("reply") is not None:
                    keys.add((r["program"], r["condition"], r["sample"]))
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=str(ROOT / "results"))
    ap.add_argument("--version", choices=["v1", "v2"], default="v1",
                    help="v2 = the rebuilt programs and the clearer task rules (see llm/README.md)")
    ap.add_argument("--programs", nargs="*", default=None, help="program names, or 'all'")
    ap.add_argument("--programs-file", default=None, help="text file with one program name per line (overrides --programs)")
    ap.add_argument("--conditions", nargs="+", default=["A", "B", "C", "D"])
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--out", default=None, help="default llm_runs/pilot.jsonl, or pilot_v2.jsonl with --version v2")
    ap.add_argument("--model", default=os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"))
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=2500)
    ap.add_argument("--reasoning-effort", default=os.environ.get("GROQ_REASONING_EFFORT") or None,
                    help="low, medium or high (gpt-oss models); omit to use the model default")
    ap.add_argument("--predicted", default=None, help="JSON {program: label} for condition E")
    ap.add_argument("--max-calls", type=int, default=0, help="stop after this many new calls (0 = no limit)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    v2 = args.version == "v2"
    if args.programs_file:
        args.programs = [l.strip() for l in Path(args.programs_file).read_text().splitlines() if l.strip()]
    if args.programs is None:
        args.programs = PILOT_V2 if v2 else PILOT
    if args.out is None:
        args.out = str(ROOT / "llm_runs" / ("pilot_v2.jsonl" if v2 else "pilot.jsonl"))
    results_dir = Path(args.results_dir)
    manifest = prompts.load_manifest(results_dir)
    programs = sorted(manifest) if args.programs == ["all"] else args.programs
    unknown = [p for p in programs if p not in manifest]
    if unknown:
        sys.exit(f"unknown programs: {unknown}")
    predicted = json.loads(Path(args.predicted).read_text()) if args.predicted else None

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    finished = done_keys(out)
    plan = [(p, c, s) for s in range(args.samples) for p in programs for c in args.conditions
            if (p, c, s) not in finished]
    total = len(programs) * len(args.conditions) * args.samples
    print(f"{total} calls planned, {total - len(plan)} already done, {len(plan)} to run")

    if args.dry_run:
        pdir = out.parent / ("dryrun_prompts_v2" if v2 else "dryrun_prompts")
        pdir.mkdir(exist_ok=True)
        chars = 0
        for p, c, s in plan:
            if s:
                continue
            msgs = prompts.build_messages(c, p, results_dir, manifest, predicted, args.version)
            text = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in msgs)
            (pdir / f"{p}_{c}.txt").write_text(text, encoding="utf-8")
            chars += len(text)
        n_prompts = sum(1 for p, c, s in plan if s == 0)
        avg_prompt = chars / max(n_prompts, 1) / 3.5
        print(f"prompts written to {pdir}")
        print(f"estimated tokens per call: about {avg_prompt:.0f} in + 800 to 2500 out (reasoning included)")
        print(f"estimated total for {len(plan)} calls: {len(plan) * (avg_prompt + 1500) / 1000:.0f}k tokens")
        return

    if args.max_calls:
        plan = plan[: args.max_calls]
    client = GroqClient(args.model, args.temperature, args.max_tokens, args.reasoning_effort)
    used = 0
    with open(out, "a", encoding="utf-8") as f:
        for i, (p, c, s) in enumerate(plan, 1):
            msgs = prompts.build_messages(c, p, results_dir, manifest, predicted, args.version)
            try:
                r = client.chat(msgs)
            except DailyLimit as e:
                print(f"\nDaily limit reached after {i - 1} calls this run. Progress is saved.")
                print("Run the same command again tomorrow to continue.")
                print(f"({str(e)[:160]})")
                return
            used += r["usage"].get("total_tokens", 0)
            rec = {"program": p, "condition": c, "sample": s, "model": r["model"],
                   "temperature": args.temperature, "max_tokens": args.max_tokens,
                   "reasoning_effort": args.reasoning_effort,
                   "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   "prompt": msgs[-1]["content"], "reply": r["content"],
                   "finish_reason": r["finish_reason"], "usage": r["usage"], "latency_s": r["latency_s"]}
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(f"[{i}/{len(plan)}] {p} {c} sample {s}: {r['usage'].get('total_tokens')} tokens "
                  f"({used} this run), finish={r['finish_reason']}", flush=True)
    print(f"done. {used} tokens used this run. Log: {out}")


if __name__ == "__main__":
    main()
