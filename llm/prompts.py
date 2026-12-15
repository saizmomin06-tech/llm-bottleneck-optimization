"""Build the prompts for conditions A to E. Only the hint block differs between conditions.

The program source is cleaned before it is shown to the model: the META dict (which holds the answer)
and the module docstring (which describes the cause) are removed, and comments are dropped. Profile
text is also scrubbed of the program's file name, which contains its class prefix.
"""
import ast
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CONDITIONS = {
    "A": "code only",
    "B": "code + measured profile",
    "C": "code + true bottleneck label",
    "D": "code + wrong bottleneck label",
    "E": "code + classifier-predicted label",
}

CLASS_TEXT = {
    "cpu": "CPU-bound (most time is spent computing on the processor)",
    "memory": "memory-bound (most time is spent allocating, copying or moving memory)",
    "io": "I/O-bound (most time is spent waiting on disk, network or other blocking calls)",
    "mixed": "mixed (no single resource dominates; time is split between computing and waiting or memory work)",
}

# Fixed, deterministic wrong label for condition D.
WRONG_LABEL = {"cpu": "io", "io": "memory", "memory": "cpu", "mixed": "cpu"}

SYSTEM = "You are an expert Python performance engineer."

TASK = """Make the following Python program run faster while keeping its behavior exactly the same.

Rules:
- The file defines workload(scale), which returns a value. Your version must return exactly the same value for every scale. Keep the name and signature of workload.
- Use only the Python standard library and numpy. Do not use subprocess or multiprocessing; threads are allowed.
- Calls to time.sleep stand in for external latency that you cannot control. Do not remove or shorten them.
- Return the complete optimized file in a single ```python code block. Outside the code block write at most two sentences.
"""


TASK_V2 = """Make the following Python program run faster while keeping its behavior the same.

Rules:
- The file defines workload(scale), which returns a value. Your version must return exactly the same value for every scale. Keep the name and signature of workload.
- Only the returned value must stay the same. How and when data is written to disk or sent to a database may change, for example by batching or buffering, but the program must still do the same file and database work: do not skip it, do not hard-code results, and do not special-case particular values of scale or of the generated data.
- Use only the Python standard library and numpy. Do not use subprocess or multiprocessing; threads are allowed.
- Calls to time.sleep stand in for external latency that you cannot control. Do not remove or shorten them.
- Return the complete optimized file in a single ```python code block. Outside the code block write at most two sentences.
"""

TASKS = {"v1": TASK, "v2": TASK_V2}


def load_manifest(results_dir):
    with open(Path(results_dir) / "manifest.csv", newline="", encoding="utf-8") as f:
        return {r["program"]: r for r in csv.DictReader(f)}


def clean_source(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    body = []
    for i, node in enumerate(tree.body):
        is_doc = (i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                  and isinstance(node.value.value, str))
        is_meta = isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "META" for t in node.targets)
        if not (is_doc or is_meta):
            body.append(node)
    tree.body = body
    return ast.unparse(tree)


def metric_lines(program, results_dir, scale=2):
    with open(Path(results_dir) / "profiles.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["program"] == program and int(r["scale"]) == scale]
    if not rows:
        return []

    def med(col):
        vals = [float(r[col]) for r in rows if r.get(col) not in (None, "")]
        return statistics.median(vals) if vals else None

    out = []
    wall = med("wall_s")
    if wall is not None:
        out.append(f"- wall time: {wall:.2f} s")
    cpu = med("cpu_util")
    if cpu is not None:
        out.append(f"- CPU utilization: {cpu * 100:.0f}% of one core")
    peak, start = med("peak_rss_mb"), med("rss_start_mb")
    if peak is not None:
        extra = f" (baseline {start:.0f} MB before the workload)" if start is not None else ""
        out.append(f"- peak memory: {peak:.0f} MB{extra}")
    wb, rb = med("write_bytes"), med("read_bytes")
    if wb is not None:
        out.append(f"- data written to disk: {wb / 2**20:.1f} MB")
    if rb is not None:
        out.append(f"- data read from disk: {rb / 2**20:.1f} MB")
    vc = med("vol_ctx")
    if vc is not None and wall:
        out.append(f"- voluntary context switches: {vc:.0f} ({vc / wall:.0f} per second)")
    return [f"Measured resource usage (median of {len(rows)} runs at scale 2):"] + out


def profile_lines(program, results_dir, top=8):
    path = Path(results_dir) / "function_profiles" / f"{program}.txt"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    idx = next((i for i, l in enumerate(lines) if l.strip().startswith("ncalls")), None)
    if idx is None:
        return []
    text = [lines[0].strip(), ""] + [l.rstrip() for l in lines[idx: idx + 1 + top]]
    text = [l.replace(f"{program}.py", "program.py") for l in text]
    return ["Function-level profile (cProfile, scale 2, sorted by own time):"] + text


def hint_block(condition, program, results_dir, manifest, predicted):
    true = manifest[program]["resource_class"]
    if condition == "A":
        return ""
    if condition == "B":
        parts = metric_lines(program, results_dir)
        prof = profile_lines(program, results_dir)
        return "\n".join(parts + ([""] + prof if prof else []))
    if condition == "C":
        label = true
    elif condition == "D":
        label = WRONG_LABEL[true]
    elif condition == "E":
        if not predicted or program not in predicted:
            raise ValueError(f"condition E needs a predicted label for {program}")
        label = predicted[program]
    else:
        raise ValueError(f"unknown condition {condition}")
    return f"Profiling shows that the dominant bottleneck of this program is: {CLASS_TEXT[label]}."


def build_messages(condition, program, results_dir, manifest, predicted=None, task="v1"):
    code = clean_source(ROOT / "programs" / f"{program}.py")
    user = TASKS[task] + f"\nProgram:\n```python\n{code}\n```\n"
    hint = hint_block(condition, program, results_dir, manifest, predicted)
    if hint:
        user += "\n" + hint + "\n"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
