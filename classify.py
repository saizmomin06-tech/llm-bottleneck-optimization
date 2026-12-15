"""Predict each program's bottleneck from its measured profile, with leave-one-program-out evaluation.

Usage:
  pip install scikit-learn            (xgboost is optional: pip install xgboost)
  python classify.py --results-dir results_windows
  python classify.py --results-dir results_windows --primary random_forest

Target: resource_class from manifest.csv (cpu, memory, io, mixed; db programs are already mapped to cpu or io).

Why leave-one-program-out: the same program at three scales and three repeats looks almost identical to a
model. If any run of a program is in the training set, testing on another run of it just measures memory.
So for every program we train on all OTHER programs and predict the held-out one. The headline number is
accuracy over programs (one prediction per program, at scale 2), with a 95% Wilson interval, because the
rows of one program are not independent.

The same held-out predictions are what condition E gives the LLM, so no program is ever labelled by a model
that saw it in training. The file predicted_labels_<model>.json is {program: label} for llm/pilot.py --predicted.
Choose the model that supplies those labels BEFORE looking at the results (--primary), not by picking the best.

Features are chosen to exist on both Windows and Linux: CPU utilisation, user/system split, memory footprint,
and disk/context-switch rates. Metrics that Windows cannot report (iowait, major faults, read/write chars) are
not used.
"""
import argparse
import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

try:
    from sklearn.dummy import DummyClassifier
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.tree import DecisionTreeClassifier
except ImportError:
    sys.exit("scikit-learn is required: pip install scikit-learn")

try:
    from xgboost import XGBClassifier
except ImportError:
    XGBClassifier = None

CLASSES = ["cpu", "memory", "io", "mixed"]
FEATURES = ["cpu_util", "user_frac", "peak_rss_mb", "footprint_mb", "write_mb_s", "read_mb_s",
            "write_ops_s", "read_ops_s", "vol_ctx_s"]
LOG = {"peak_rss_mb", "footprint_mb", "write_mb_s", "read_mb_s", "write_ops_s", "read_ops_s", "vol_ctx_s"}
MB = 2**20


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else 0.0
    except (TypeError, ValueError):
        return 0.0


def load(results_dir):
    d = Path(results_dir)
    with open(d / "manifest.csv", newline="", encoding="utf-8") as f:
        target = {r["program"]: r["resource_class"] for r in csv.DictReader(f)}
    groups = defaultdict(list)
    with open(d / "profiles.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            groups[(r["program"], int(r["scale"]))].append(r)
    rows = []
    for (prog, scale), rs in sorted(groups.items()):
        def med(key):
            return statistics.median(num(r[key]) for r in rs)
        wall = max(med("wall_s"), 1e-9)
        cpu = med("user_s") + med("sys_s")
        feats = {
            "cpu_util": med("cpu_util"),
            "user_frac": med("user_s") / max(cpu, 1e-9),
            "peak_rss_mb": med("peak_rss_mb"),
            "footprint_mb": max(med("peak_rss_mb") - med("rss_start_mb"), 0.0),
            "write_mb_s": med("write_bytes") / MB / wall,
            "read_mb_s": med("read_bytes") / MB / wall,
            "write_ops_s": med("write_count") / wall,
            "read_ops_s": med("read_count") / wall,
            "vol_ctx_s": med("vol_ctx") / wall,
        }
        rows.append(dict(program=prog, scale=scale, label=target[prog], **feats))
    return rows


def matrix(rows, log):
    cols = []
    for k in FEATURES:
        v = np.array([r[k] for r in rows], dtype=float)
        cols.append(np.log1p(np.maximum(v, 0)) if (log and k in LOG) else v)
    return np.column_stack(cols)


def rule(raw):
    """Fixed hand-written thresholds from what each metric means, set before running this comparison.

    Caveat: I had already seen the raw profile numbers when choosing them, so treat the rule's score as
    slightly optimistic, not as a fully blind baseline.
    """
    f = dict(zip(FEATURES, raw))
    if f["cpu_util"] < 0.5:
        return "io"
    if f["cpu_util"] < 0.85:
        return "mixed"
    if f["footprint_mb"] >= 100:
        return "memory"
    return "cpu"


def make_models():
    m = {
        "majority": lambda: DummyClassifier(strategy="most_frequent"),
        "logistic_regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(
            C=1.0, max_iter=5000, class_weight="balanced")),
        "decision_tree": lambda: DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0),
        "random_forest": lambda: RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=0),
        "gradient_boosting": lambda: GradientBoostingClassifier(n_estimators=100, max_depth=2, random_state=0),
    }
    if XGBClassifier is not None:
        m["xgboost"] = lambda: XGBClassifier(n_estimators=100, max_depth=2, learning_rate=0.1,
                                             eval_metric="mlogloss", random_state=0, verbosity=0)
    return m


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def lopo(rows, build, use_rule=False):
    progs = sorted({r["program"] for r in rows})
    Xlog, Xraw = matrix(rows, True), matrix(rows, False)
    y = np.array([r["label"] for r in rows])
    pred = np.empty(len(rows), dtype=object)
    for p in progs:
        te = np.array([r["program"] == p for r in rows])
        if use_rule:
            pred[te] = [rule(x) for x in Xraw[te]]
            continue
        enc = LabelEncoder().fit(y[~te])
        model = build()
        model.fit(Xlog[~te], enc.transform(y[~te]))
        pred[te] = enc.inverse_transform(np.asarray(model.predict(Xlog[te])).astype(int))
    return pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default="results")
    ap.add_argument("--primary", default="random_forest",
                    help="model whose held-out predictions become predicted_labels.json (choose before looking)")
    ap.add_argument("--out", default="classifier_results")
    args = ap.parse_args()

    rows = load(args.results_dir)
    progs = sorted({r["program"] for r in rows})
    truth = {r["program"]: r["label"] for r in rows}
    counts = Counter(truth.values())
    models = make_models()
    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)
    y = np.array([r["label"] for r in rows])
    s2 = np.array([r["scale"] == 2 for r in rows])

    lines = [f"results dir: {args.results_dir}",
             f"{len(progs)} programs, {len(rows)} program-scale rows; classes: " +
             ", ".join(f"{c}={counts.get(c, 0)}" for c in CLASSES),
             "evaluation: leave-one-program-out; headline = accuracy over programs at scale 2 (95% Wilson interval)",
             "features: " + ", ".join(FEATURES), ""]
    header = f"{'model':22s} {'program acc':>12s} {'95% interval':>16s} {'all-rows acc':>13s} {'macro-F1':>9s}"
    lines.append(header)
    all_pred, summaries = {}, {}
    for name in ["rule"] + list(models):
        pred = lopo(rows, models.get(name), use_rule=(name == "rule"))
        all_pred[name] = pred
        k = int(sum(pred[s2] == y[s2]))
        n = int(s2.sum())
        lo, hi = wilson(k, n)
        acc_all = float(np.mean(pred == y))
        f1 = f1_score(y, pred, average="macro", labels=CLASSES, zero_division=0)
        summaries[name] = (k, n)
        lines.append(f"{name:22s} {k:>5d}/{n:<6d} {lo:6.2f}-{hi:<9.2f} {acc_all:13.2f} {f1:9.2f}")
    lines += ["", "per-class recall over programs (scale 2):"]
    for name, pred in all_pred.items():
        parts = []
        for c in CLASSES:
            idx = s2 & (y == c)
            parts.append(f"{c}={int(sum(pred[idx] == c))}/{int(idx.sum())}")
        lines.append(f"  {name:22s} " + "  ".join(parts))
    lines += ["", "programs each model gets wrong (scale 2): true -> predicted"]
    for name, pred in all_pred.items():
        if name == "majority":
            continue
        wrong = [f"{r['program']} {r['label']}->{p}" for r, p, m in zip(rows, pred, s2) if m and p != r["label"]]
        lines.append(f"  {name}: " + ("; ".join(wrong) if wrong else "none"))

    # descriptive only: which features the forest uses when trained on everything
    if "random_forest" in models:
        enc = LabelEncoder().fit(y)
        rf = models["random_forest"]()
        rf.fit(matrix(rows, True), enc.transform(y))
        imp = sorted(zip(FEATURES, rf.feature_importances_), key=lambda t: -t[1])
        lines += ["", "random forest feature importance (fit on all data, descriptive only):"]
        lines += [f"  {k:14s} {v:.3f}" for k, v in imp]

    if args.primary not in all_pred:
        sys.exit(f"unknown --primary {args.primary}; choose from {', '.join(all_pred)}")
    primary = {r["program"]: str(p) for r, p, m in zip(rows, all_pred[args.primary], s2) if m}
    (out_dir / f"predicted_labels_{args.primary}.json").write_text(json.dumps(primary, indent=1, sort_keys=True))
    with open(out_dir / "predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["program", "scale", "true"] + list(all_pred))
        for i, r in enumerate(rows):
            w.writerow([r["program"], r["scale"], r["label"]] + [all_pred[m][i] for m in all_pred])
    lines += ["", f"condition E labels: {out_dir / ('predicted_labels_' + args.primary + '.json')} "
                  f"(held-out predictions from {args.primary})",
              "CAUTION: with this few programs the intervals are wide; report them, do not hide them."]
    text = "\n".join(lines)
    (out_dir / "classifier_report.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
