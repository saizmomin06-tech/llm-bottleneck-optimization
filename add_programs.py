"""Split ChatGPT batch files into program files, check them, and sort them into PASS / REVIEW / REJECT.

Usage:
  python add_programs.py batches/batch1.txt batches/batch2.txt ...        # check only
  python add_programs.py batches/*.txt --install                           # also copy PASS programs into programs/
  python add_programs.py batches/*.txt --install --accept-review a,b,c     # also install these REVIEW programs

Each batch file holds programs separated by lines like:   # ===== FILE: cpu_something.py =====

What it does, in order, for every program:
  1. static checks (no running): format (docstring, META, workload(scale)), imports, dangerous calls,
     paths outside the temp folder, network addresses other than localhost, names that hint at the
     performance problem, signs of constant data or closed-form shortcuts, length, near-duplicates.
  2. dynamic checks (runs the program, only if it passed the static safety checks): deterministic
     result, run time and memory limits, grows with `scale`, and measured CPU use / memory against
     the claimed label.
Outputs go to incoming/: programs_new (PASS), programs_review (REVIEW), programs_rejected (REJECT)
and validation_report.csv.

SAFETY: this RUNS code written by another AI. The static scan blocks obvious dangerous calls, but it
is a guard against accidents, not a sandbox. Run it on a machine with nothing important exposed.
"""
import argparse
import builtins
import ast
import csv
import io
import json
import keyword
import os
import re
import statistics
import subprocess
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROGRAMS = ROOT / "programs"
RUNNER = ROOT / "runner.py"
EVAL_RUNNER = ROOT / "llm" / "eval_runner.py"
SCRATCH = ROOT / "scratch"

LABELS = {"cpu", "memory", "io", "db", "mixed"}
PREFIX = {"cpu": "cpu_", "memory": "mem_", "io": "io_", "db": "db_", "mixed": "mixed_"}
DELIM = re.compile(r"^[ \t]*#\s*=+\s*FILE:\s*(\S+?)\s*=+[ \t]*$", re.M)
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,60}\.py$")

BLOCKED_MODULES = {"subprocess", "multiprocessing", "shutil", "ctypes", "importlib", "urllib", "http",
                   "ftplib", "smtplib", "telnetlib", "webbrowser", "requests", "xmlrpc", "ssl", "pty",
                   "signal", "resource", "winreg", "msvcrt", "fcntl", "pwd", "grp"}
BLOCKED_OS = {"system", "popen", "remove", "unlink", "rmdir", "removedirs", "kill", "killpg", "fork",
              "forkpty", "execv", "execve", "execl", "execle", "execlp", "execlpe", "execvp", "execvpe",
              "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe",
              "startfile", "chmod", "chown", "rename", "replace", "symlink", "link", "putenv", "chdir"}
BLOCKED_CALLS = {"eval", "exec", "__import__", "compile", "input", "breakpoint", "exit", "quit"}
LEAK_WORDS = re.compile(r"(slow|naive|inefficien|unbuffer|wasteful|bottleneck|optimi[sz]|brute|redundan|"
                        r"needless|unnecessar|expensive|cpu_bound|io_bound|memory_bound)", re.I)
MATH_COLLAPSE = re.compile(r"(fib|factorial|prime|gcd|binom|divisor|collatz_sum|triangular)", re.I)
SEEDED = re.compile(r"(Random\(|default_rng\(|RandomState\(|random\.seed\(|np\.random\.seed\()")
CONST_NUMPY = re.compile(r"\b(?:np|numpy)\.(ones|zeros|full|arange|ones_like|zeros_like)\(")
IPV4 = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
STDLIB = getattr(sys, "stdlib_module_names", None)


# ---------------------------------------------------------------- splitting

def split_batch(text):
    """Return [(filename, code)] from one batch file."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"^\s*```[a-zA-Z]*[ \t]*\n", "", text)
    text = re.sub(r"\n[ \t]*```[ \t]*\s*$", "\n", text)
    marks = list(DELIM.finditer(text))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        code = text[m.end():end].strip("\n")
        code = re.sub(r"^\s*```[a-zA-Z]*[ \t]*\n", "", code)
        code = re.sub(r"\n[ \t]*```[ \t]*$", "", code)
        out.append((m.group(1).strip(), code.rstrip() + "\n"))
    return out


# ---------------------------------------------------------------- static checks

def tokens_of(code, normalize):
    toks = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
                          tokenize.DEDENT, tokenize.ENDMARKER):
                continue
            if t.type == tokenize.STRING:
                toks.append("S")
            elif t.type == tokenize.NUMBER:
                toks.append("N")
            elif (normalize and t.type == tokenize.NAME and not keyword.iskeyword(t.string)
                  and not hasattr(builtins, t.string)):
                toks.append("I")
            else:
                toks.append(t.string)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return set()
    return {tuple(toks[i:i + 5]) for i in range(max(len(toks) - 4, 0))}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def static_check(name, code):
    """Return (reject_reasons, review_reasons, info)."""
    rej, rev, info = [], [], {}
    if not NAME_RE.match(name):
        rej.append("bad file name (use lowercase letters, digits, underscores, ending .py)")
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return rej + [f"syntax error: {e.msg} (line {e.lineno})"], rev, info

    # META
    meta = None
    for node in tree.body:
        if (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "META" for t in node.targets)):
            try:
                meta = ast.literal_eval(node.value)
            except Exception:
                meta = None
    if not isinstance(meta, dict) or not {"label", "difficulty", "cause"} <= set(meta):
        rej.append("missing or malformed META (needs label, difficulty, cause)")
    else:
        info.update(label=meta["label"], difficulty=meta["difficulty"])
        if meta["label"] not in LABELS:
            rej.append(f"unknown label {meta['label']!r}")
        elif not name.startswith(PREFIX[meta["label"]]):
            rej.append(f"file name should start with {PREFIX[meta['label']]!r} for label {meta['label']!r}")
        if meta["difficulty"] not in ("obvious", "subtle"):
            rej.append("difficulty must be 'obvious' or 'subtle'")
        if not isinstance(meta["cause"], str) or len(meta["cause"]) < 8:
            rev.append("META cause is empty or too short")
    if ast.get_docstring(tree) is None:
        rev.append("no module docstring")

    # workload(scale)
    wl = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "workload"]
    if not wl:
        rej.append("no workload(scale) function at module level")
    else:
        a = wl[0].args
        if len(a.args) != 1 or a.vararg or a.kwonlyargs or a.defaults:
            rej.append("workload must take exactly one argument: workload(scale)")

    # imports and calls
    sleeps, uses_socket, uses_sqlite = 0, False, False
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for mod in mods:
                top = mod.split(".")[0]
                if top in BLOCKED_MODULES:
                    rej.append(f"blocked import: {mod}")
                elif top != "numpy" and STDLIB is not None and top not in STDLIB:
                    rej.append(f"non-stdlib import: {mod}")
                if top == "socket":
                    uses_socket = True
                if top == "sqlite3":
                    uses_sqlite = True
            if isinstance(node, ast.ImportFrom) and (node.module or "") == "os":
                bad = [a.name for a in node.names if a.name in BLOCKED_OS]
                if bad:
                    rej.append(f"blocked os function imported: {', '.join(bad)}")
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in BLOCKED_CALLS:
                rej.append(f"calls {f.id}()")
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                if f.value.id == "os" and f.attr in BLOCKED_OS:
                    rej.append(f"calls os.{f.attr}()")
                if f.value.id == "sys" and f.attr == "exit":
                    rej.append("calls sys.exit()")
                if f.value.id == "time" and f.attr == "sleep":
                    sleeps += 1
            if isinstance(f, ast.Name) and f.id == "print":
                rev.append("prints output")
            if isinstance(f, ast.Name) and f.id == "open" and node.args:
                a0 = node.args[0]
                if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                    v = a0.value
                    if v.startswith(("/", "~", "\\")) or ".." in v or re.match(r"^[A-Za-z]:", v):
                        rej.append(f"opens a fixed path outside the temp folder: {v!r}")
                    else:
                        rev.append(f"opens a relative path {v!r}; use the temp folder")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            v = node.value
            if re.search(r"https?://|www\.", v):
                rej.append("contains a web address")
            for ip in IPV4.findall(v):
                if ip not in ("127.0.0.1", "0.0.0.0"):
                    rej.append(f"network address other than localhost: {ip}")
    if uses_socket and "127.0.0.1" not in code and "localhost" not in code:
        rev.append("uses socket without an explicit localhost address")
    if "TemporaryDirectory" not in code and "mkdtemp" not in code and re.search(r"\bopen\(", code):
        rev.append("opens files but does not use a temporary directory")
    info.update(sleeps=sleeps, uses_sqlite=uses_sqlite)
    if info.get("label") == "db" and not uses_sqlite:
        rej.append("label is db but sqlite3 is not used")
    if sleeps and info.get("label") not in ("io", "mixed"):
        rev.append("uses time.sleep outside io/mixed programs")

    # name leaks
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
    leaks = sorted(n for n in names if LEAK_WORDS.search(n))
    if leaks:
        rev.append("names hint at the performance problem: " + ", ".join(leaks[:4]))
    collapse = sorted(n for n in names if MATH_COLLAPSE.search(n))
    if collapse:
        rev.append("pure-math task may collapse under memoization or a formula: " + ", ".join(collapse[:3]))

    # shortcut heuristics
    if CONST_NUMPY.search(code):
        rev.append("constant numpy data (ones/zeros/full/arange): result may be computable by formula")
    if not SEEDED.search(code) and info.get("label") != "db":
        rev.append("no seeded pseudo-random data")

    # length
    lines = [l for l in code.splitlines() if l.strip()]
    info["lines"] = len(lines)
    if len(lines) > 100:
        rej.append(f"too long ({len(lines)} lines)")
    elif len(lines) > 60 or len(lines) < 12:
        rev.append(f"length {len(lines)} lines is outside 12 to 60")
    return rej, rev, info


# ---------------------------------------------------------------- dynamic checks

def run_json(script, path, scale, timeout=60):
    SCRATCH.mkdir(exist_ok=True)
    env = dict(os.environ, BENCH_TMP=str(SCRATCH), PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-I", str(script), str(path), str(scale)], capture_output=True,
                       text=True, timeout=timeout, env=env, cwd=str(SCRATCH))
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip().splitlines()[-1][:160] if p.stderr.strip() else "non-zero exit")
    return json.loads(p.stdout.strip().splitlines()[-1])


def dynamic_check(path, label):
    rej, rev, m = [], [], {}
    try:
        a = run_json(EVAL_RUNNER, path, 1)
        if a["wall_s"] > 10:
            return [f"too slow at scale 1 ({a['wall_s']:.1f} s)"], rev, m
        b = run_json(EVAL_RUNNER, path, 1)
        if a["digest"] != b["digest"]:
            return ["result differs between two identical runs (not deterministic)"], rev, m
        c = run_json(EVAL_RUNNER, path, 2)
        if c["digest"] == a["digest"]:
            rev.append("same result at scales 1 and 2")
        m1, m2, m3 = (run_json(RUNNER, path, s) for s in (1, 2, 3))
    except subprocess.TimeoutExpired:
        return ["timed out (over 60 s)"], rev, m
    except (RuntimeError, ValueError, KeyError) as e:
        return [f"crashed: {e}"], rev, m

    w1, w3 = m1["wall_s"], m3["wall_s"]
    foot1 = m1["peak_rss_mb"] - m1["rss_start_mb"]
    foot2 = m2["peak_rss_mb"] - m2["rss_start_mb"]
    foot3 = m3["peak_rss_mb"] - m3["rss_start_mb"]
    cpu2 = m2["cpu_util"]
    m.update(wall1=round(w1, 2), wall3=round(w3, 2), peak3_mb=round(m3["peak_rss_mb"]), cpu_util2=round(cpu2, 2),
             footprint2_mb=round(foot2))
    if w3 > 15 or m3["peak_rss_mb"] > 1200:
        rej.append(f"too heavy at scale 3 ({w3:.1f} s, {m3['peak_rss_mb']:.0f} MB)")
    if w1 < 0.05:
        rev.append(f"very fast at scale 1 ({w1:.3f} s)")
    elif w1 > 4:
        rev.append(f"slow at scale 1 ({w1:.1f} s)")
    if 8 < w3 <= 15 or 800 < m3["peak_rss_mb"] <= 1200:
        rev.append(f"heavy at scale 3 ({w3:.1f} s, {m3['peak_rss_mb']:.0f} MB)")
    if (m3.get("write_bytes") or 0) > 300 * 2**20:
        rev.append("writes more than 300 MB at scale 3")
    if w1 > 0 and w3 / w1 < 1.3 and (foot1 <= 0 or foot3 / max(foot1, 1e-9) < 1.3):
        rev.append("run time and memory barely grow with scale")

    # does the measured behaviour support the claimed label?
    if label == "cpu" and cpu2 < 0.80:
        rev.append(f"label cpu but CPU use is only {cpu2:.2f} of a core")
    elif label == "memory" and foot2 < 40 and cpu2 > 0.9:
        rev.append(f"label memory but footprint is small ({foot2:.0f} MB); check it is a cache or access-pattern case")
    elif label == "io" and cpu2 > 0.5:
        rev.append(f"label io but CPU use is {cpu2:.2f} of a core")
    elif label == "mixed" and ((cpu2 > 0.95 and foot2 < 60) or cpu2 < 0.08):
        rev.append(f"label mixed but it looks like a single behaviour (CPU use {cpu2:.2f}, footprint {foot2:.0f} MB)")
    return rej, rev, m


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batches", nargs="+")
    ap.add_argument("--out-dir", default="incoming")
    ap.add_argument("--install", action="store_true", help="copy PASS programs into programs/")
    ap.add_argument("--accept-review", default="", help="comma-separated REVIEW names to install as well")
    ap.add_argument("--no-run", action="store_true", help="static checks only; do not run any program")
    args = ap.parse_args()

    out = ROOT / args.out_dir
    for sub in ("programs_new", "programs_review", "programs_rejected"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    existing = {p.stem: p for p in PROGRAMS.glob("*.py")}
    known = {n: (tokens_of(p.read_text(encoding="utf-8"), False), tokens_of(p.read_text(encoding="utf-8"), True))
             for n, p in existing.items()}

    items = []  # (batch_file, name, code)
    for b in args.batches:
        raw = Path(b).read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:  # file saved as ANSI/cp1252 by an editor
            text = raw.decode("cp1252", errors="replace")
            print(f"warning: {b} is not UTF-8; read as cp1252")
        parts = split_batch(text)
        if not parts:
            print(f"warning: no '# ===== FILE: name.py =====' lines found in {b}")
        for name, code in parts:
            items.append((Path(b).name, name, code))
    print(f"{len(items)} programs found in {len(args.batches)} batch files\n")

    rows, seen_names = [], set()
    sleepers_in_batch = {}
    for batch, name, code in items:
        stem = name[:-3] if name.endswith(".py") else name
        rej, rev, info = static_check(name, code)
        if stem in existing or stem in seen_names:
            rej.append("a program with this name already exists")
        seen_names.add(stem)
        raw, norm = tokens_of(code, False), tokens_of(code, True)
        for other, (r2, n2) in known.items():
            if other != stem and (jaccard(raw, r2) >= 0.5 or jaccard(norm, n2) >= 0.85):
                rej.append(f"near-duplicate of {other}")
                break
        label = info.get("label", "")
        if info.get("sleeps"):
            sleepers_in_batch[batch] = sleepers_in_batch.get(batch, 0) + 1
            if sleepers_in_batch[batch] > 2:
                rev.append("more than 2 time.sleep programs in this batch")

        metrics = {}
        if not rej and not args.no_run:
            tmp = out / "programs_new" / f"_check_{stem}.py"
            tmp.write_text(code, encoding="utf-8")
            try:
                drej, drev, metrics = dynamic_check(tmp, label)
            finally:
                tmp.unlink(missing_ok=True)
            rej += drej
            rev += drev
        verdict = "REJECT" if rej else ("REVIEW" if rev else "PASS")
        if verdict != "REJECT":
            known[stem] = (raw, norm)
        folder = {"PASS": "programs_new", "REVIEW": "programs_review", "REJECT": "programs_rejected"}[verdict]
        (out / folder / (stem + ".py")).write_text(code, encoding="utf-8")
        rc = ""
        if label == "db" and metrics:
            rc = "cpu" if metrics.get("cpu_util2", 0) >= 0.6 else "io"
        rows.append(dict(program=stem, batch=batch, label=label, difficulty=info.get("difficulty", ""),
                         lines=info.get("lines", ""), verdict=verdict, resource_class_suggested=rc,
                         reasons="; ".join(rej + rev), **{k: metrics.get(k, "") for k in
                         ("wall1", "wall3", "peak3_mb", "cpu_util2", "footprint2_mb")}))
        tag = {"PASS": "PASS  ", "REVIEW": "REVIEW", "REJECT": "REJECT"}[verdict]
        print(f"{tag} {stem:34s} {('; '.join(rej + rev))[:110]}", flush=True)

    if rows:
        with open(out / "validation_report.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    print("\nsummary (verdicts by label):")
    for lab in sorted({r["label"] for r in rows} | {""}):
        rs = [r for r in rows if r["label"] == lab]
        if not rs:
            continue
        c = {v: sum(1 for r in rs if r["verdict"] == v) for v in ("PASS", "REVIEW", "REJECT")}
        ln = [r["lines"] for r in rs if isinstance(r["lines"], int)]
        spread = f"lines min/median/max {min(ln)}/{int(statistics.median(ln))}/{max(ln)}" if ln else ""
        print(f"  {lab or '(no label)':8s} PASS={c['PASS']} REVIEW={c['REVIEW']} REJECT={c['REJECT']}  {spread}")
    print(f"\nreport: {out / 'validation_report.csv'}")

    if args.install:
        accept = {s.strip() for s in args.accept_review.split(",") if s.strip()}
        chosen = [r for r in rows if r["verdict"] == "PASS" or (r["verdict"] == "REVIEW" and r["program"] in accept)]
        PROGRAMS.mkdir(exist_ok=True)
        names_file = ROOT / "new_programs.txt"
        have = set(names_file.read_text().split()) if names_file.exists() else set()
        rc_file = ROOT / "resource_class_new.json"
        rc = json.loads(rc_file.read_text()) if rc_file.exists() else {}
        for r in chosen:
            src = out / ("programs_new" if r["verdict"] == "PASS" else "programs_review") / (r["program"] + ".py")
            (PROGRAMS / (r["program"] + ".py")).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            have.add(r["program"])
            if r["resource_class_suggested"]:
                rc[r["program"]] = r["resource_class_suggested"]
        names_file.write_text("\n".join(sorted(have)) + "\n")
        rc_file.write_text(json.dumps(rc, indent=1, sort_keys=True))
        print(f"installed {len(chosen)} programs into {PROGRAMS}")
        print("next: python collect.py --names-file new_programs.txt --out results_windows_new")


if __name__ == "__main__":
    main()
