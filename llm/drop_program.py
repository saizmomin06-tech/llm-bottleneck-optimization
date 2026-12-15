"""Remove every record of one program from a pilot log and its evaluation CSV, so it can be re-run.

Usage:  python llm/drop_program.py mixed_log_then_hash --jsonl llm_runs/pilot_v2.jsonl --csv llm_runs/pilot_v2_eval.csv
"""
import argparse
import csv
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("program")
ap.add_argument("--jsonl", required=True)
ap.add_argument("--csv", default="")
a = ap.parse_args()

p = Path(a.jsonl)
lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
keep = [l for l in lines if json.loads(l).get("program") != a.program]
p.write_text("\n".join(keep) + ("\n" if keep else ""), encoding="utf-8")
print(f"{a.jsonl}: removed {len(lines) - len(keep)} records of {a.program}, kept {len(keep)}")
if a.csv and Path(a.csv).exists():
    with open(a.csv, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    kept = [r for r in rows if r["program"] != a.program]
    with open(a.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept)
    print(f"{a.csv}: removed {len(rows) - len(kept)} rows, kept {len(kept)}")
