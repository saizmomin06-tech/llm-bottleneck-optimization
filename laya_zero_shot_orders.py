"""Zero-shot Laya baseline: text-serialised runtime profiles -> bottleneck class (cpu / memory / io / mixed).

Usage (from this folder):   python laya_zero_shot.py            (all 132 programs, 4 option orders, about 10 min on CPU)
                            python laya_zero_shot.py --limit 5  (quick test first)
Needs:  pip install laya      (Python 3.10+; downloads about 800 MB of weights on first run)
No training of any kind is done: this is the checkpoint exactly as published.
"""
import argparse, csv, json, os, statistics, sys, time
os.environ.setdefault("USE_TF", "0")

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = ["cpu", "memory", "io", "mixed"]


def load_programs(data_dir, scale="2"):
    rows = list(csv.DictReader(open(os.path.join(data_dir, "profiles.csv"), newline="")))
    labels = {r["program"]: r["resource_class"] for r in csv.DictReader(open(os.path.join(data_dir, "manifest.csv"), newline=""))}
    def f(r, k):
        try:
            return float(r[k])
        except (KeyError, ValueError):
            return 0.0
    by = {}
    for r in rows:
        if r["scale"] == scale:
            by.setdefault(r["program"], []).append(r)
    out = {}
    for p, rs in by.items():
        med = lambda fn: statistics.median(fn(r) for r in rs)
        wall = med(lambda r: f(r, "wall_s"))
        user, sysc = med(lambda r: f(r, "user_s")), med(lambda r: f(r, "sys_s"))
        out[p] = {
            "label": labels[p],
            "wall_s": wall,
            "cpu_util": med(lambda r: f(r, "cpu_util")),
            "user_frac": user / (user + sysc) if user + sysc > 0 else 1.0,
            "peak_rss_mb": med(lambda r: f(r, "peak_rss_mb")),
            "growth_mb": med(lambda r: f(r, "peak_rss_mb") - f(r, "rss_start_mb")),
            "write_mb_s": med(lambda r: f(r, "write_bytes")) / 1e6 / wall,
            "read_mb_s": med(lambda r: f(r, "read_bytes")) / 1e6 / wall,
            "write_ops_s": med(lambda r: f(r, "write_count")) / wall,
            "vol_ctx_s": med(lambda r: f(r, "vol_ctx")) / wall,
        }
    return out


def serialise(d):
    return (
        "A Python program was run on a laptop and its resource use was measured. "
        f"It ran for {d['wall_s']:.1f} seconds. "
        f"CPU utilisation (CPU time divided by elapsed time) was {d['cpu_util']:.2f}. "
        f"{100 * d['user_frac']:.0f}% of the CPU time was spent in user code. "
        f"Peak memory was {d['peak_rss_mb']:.0f} MB, and memory grew by {d['growth_mb']:.0f} MB during the run. "
        f"Data written to disk: {d['write_mb_s']:.2f} MB per second in {d['write_ops_s']:.1f} write operations per second. "
        f"Data read from disk: {d['read_mb_s']:.2f} MB per second. "
        f"Voluntary context switches: {d['vol_ctx_s']:.0f} per second."
    )


QUESTIONS = {
    "bare": {"bottleneck": {"type": "choice", "instructions": "What is the dominant performance bottleneck of this program?",
             "criteria": {"cpu": "CPU-bound", "memory": "memory-bound", "io": "I/O-bound", "mixed": "mixed"}}},
    "described": {"bottleneck": {"type": "choice", "instructions": "What limits the speed of this program?",
             "criteria": {"cpu": "the processor is busy almost all the time computing",
                          "memory": "the program is slowed by moving or copying large amounts of memory",
                          "io": "the program mostly waits for disk or for remote services, so the processor is idle much of the time",
                          "mixed": "the program spends comparable time computing and waiting or moving memory"}}},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(HERE, "data"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(HERE, "laya_raw_orders.json"))
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--variants", default="described", help="comma list: bare,described")
    args = ap.parse_args()

    progs = load_programs(args.data)
    names = sorted(progs)
    if args.limit:
        names = names[: args.limit]
    print(f"{len(names)} programs; example state:\n{serialise(progs[names[0]])}\n")

    import laya
    print("laya", laya.__version__, "- loading the classic English checkpoint (vegaml=False)...")
    t0 = time.time()
    agent = laya.load("convaiinnovations/laya", vegaml=False)
    print(f"loaded in {time.time() - t0:.0f}s")

    states = [serialise(progs[n]) for n in names]
    variants = args.variants.split(",")
    results = {}
    for variant in variants:
        for rot in range(4):
            order = CLASSES[rot:] + CLASSES[:rot]
            crit = QUESTIONS[variant]["bottleneck"]["criteria"]
            q = {"bottleneck": dict(QUESTIONS[variant]["bottleneck"], criteria={k: crit[k] for k in order})}
            t0 = time.time()
            res = agent.predict_batch(states, q, batch_size=args.batch)
            results[(variant, rot)] = (order, res)
            print(f"variant '{variant}' option order {order} done in {time.time() - t0:.0f}s")

    raw = []
    for i, n in enumerate(names):
        row = {"program": n, "true": progs[n]["label"], "state": states[i]}
        for (variant, rot), (order, res) in results.items():
            a = res[i]["answers"]["bottleneck"]
            row[f"{variant}_rot{rot}"] = {"order": order, "choice": a.get("choice"), "probabilities": a.get("probabilities"), "confidence": a.get("confidence")}
        raw.append(row)
    json.dump(raw, open(args.out, "w"), indent=1, default=str)

    print("\nzero-shot accuracy by option order (no training, no calibration):")
    for (variant, rot), (order, res) in results.items():
        key = f"{variant}_rot{rot}"
        ok = sum(r[key]["choice"] == r["true"] for r in raw)
        picks = {c: sum(r[key]["choice"] == c for r in raw) for c in CLASSES}
        print(f"  {variant:10s} order {order}: {ok}/{len(raw)} ({100 * ok / len(raw):.1f}%)  answers given: {picks}")
    print(f"\nwrote {args.out} - send me this file")


if __name__ == "__main__":
    main()
