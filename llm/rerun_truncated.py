"""Rerun only the big-program calls that were cut off (finish_reason=length) with a larger max_tokens.

  python llm/rerun_truncated.py --dry-run
  python llm/rerun_truncated.py            # resumes daily; stops cleanly at the Groq daily limit

Reads llm_runs/big.jsonl (never modified) and appends to llm_runs/big_rerun.jsonl.
chatgpt_1_library_lending is skipped (too long for the output limit; reported as such).
Then:  python llm/evaluate.py llm_runs/big_rerun.jsonl
"""
import argparse, datetime, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prompts  # noqa: E402
from groq_client import DailyLimit, GroqClient  # noqa: E402
from pilot import done_keys  # noqa: E402

SKIP = {"chatgpt_1_library_lending"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(prompts.ROOT / "llm_runs" / "big.jsonl"))
    ap.add_argument("--out", default=str(prompts.ROOT / "llm_runs" / "big_rerun.jsonl"))
    ap.add_argument("--results-dir", default=str(prompts.ROOT / "results_windows_big"))
    ap.add_argument("--max-tokens", type=int, default=6000)
    ap.add_argument("--model", default="openai/gpt-oss-120b")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cut = []
    for line in Path(a.src).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("finish_reason") == "length" and r["program"] not in SKIP:
                cut.append((r["program"], r["condition"], r["sample"]))
    out = Path(a.out)
    fin = done_keys(out)
    plan = [k for k in cut if k not in fin]
    print(f"{len(cut)} truncated calls to redo (skipping {sorted(SKIP)}), {len(cut)-len(plan)} already done, {len(plan)} to run")
    if a.dry_run:
        return
    results_dir = Path(a.results_dir)
    manifest = prompts.load_manifest(results_dir)
    client = GroqClient(a.model, a.temperature, a.max_tokens, None)
    used = 0
    with open(out, "a", encoding="utf-8") as f:
        for i, (p, c, s) in enumerate(plan, 1):
            msgs = prompts.build_messages(c, p, results_dir, manifest, None, "v2")
            try:
                r = client.chat(msgs)
            except DailyLimit as e:
                print(f"\nDaily limit reached after {i-1} calls this run. Progress is saved.\nRun the same command again tomorrow.")
                return
            used += r["usage"].get("total_tokens", 0)
            rec = {"program": p, "condition": c, "sample": s, "model": r["model"], "temperature": a.temperature,
                   "max_tokens": a.max_tokens, "reasoning_effort": None,
                   "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   "prompt": msgs[-1]["content"], "reply": r["content"], "finish_reason": r["finish_reason"],
                   "usage": r["usage"], "latency_s": r["latency_s"]}
            f.write(json.dumps(rec) + "\n"); f.flush()
            print(f"[{i}/{len(plan)}] {p} {c} sample {s}: {r['usage'].get('total_tokens')} tokens ({used} this run), finish={r['finish_reason']}", flush=True)
    print(f"done. {used} tokens used. Log: {out}")

if __name__ == "__main__":
    main()
