"""Check that this machine can run the benchmark programs.

Run:  python check_env.py
It runs every program once at scale 1 and writes check_env_report.txt next to this script.
Send the contents of that file back so any problem can be fixed.
"""
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
lines = []


def log(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def save():
    (ROOT / "check_env_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


log(f"python {sys.version.split()[0]} | {platform.platform()} | {platform.machine()}")
missing = []
for name in ("psutil", "numpy", "sqlite3"):
    try:
        m = __import__(name)
        log(f"{name}: {getattr(m, '__version__', getattr(m, 'sqlite_version', 'ok'))}")
    except ImportError as e:
        log(f"{name}: MISSING ({e})")
        missing.append(name)
if missing:
    log("")
    log("Install the missing packages with:  pip install " + " ".join(n for n in missing if n != "sqlite3"))
    save()
    sys.exit(1)

import psutil  # noqa: E402

log(f"cpu cores: {psutil.cpu_count(logical=False)} physical / {psutil.cpu_count()} logical")
log(f"ram: {psutil.virtual_memory().total / 2**30:.1f} GB total, {psutil.virtual_memory().available / 2**30:.1f} GB free")
bat = getattr(psutil, "sensors_battery", lambda: None)()
log("power: " + ("no battery detected" if bat is None else ("plugged in" if bat.power_plugged else "ON BATTERY (plug in for benchmarking)")))

scratch = ROOT / "scratch"
scratch.mkdir(exist_ok=True)
try:
    probe = scratch / "write_test.tmp"
    probe.write_bytes(b"x")
    probe.unlink()
    log(f"scratch folder writable: {scratch}")
except OSError as e:
    log(f"scratch folder NOT writable: {e}")

log("")
log("running every program once at scale 1 ...")
env = dict(os.environ, BENCH_TMP=str(scratch))
ok, failed, null_fields = 0, [], set()
for path in sorted((ROOT / "programs").glob("*.py")):
    try:
        p = subprocess.run([sys.executable, "-I", str(ROOT / "runner.py"), str(path), "1"],
                           capture_output=True, text=True, timeout=180, env=env)
    except subprocess.TimeoutExpired:
        failed.append((path.stem, "timed out after 180 s"))
        log(f"  {path.stem:28s} TIMEOUT")
        continue
    if p.returncode != 0:
        failed.append((path.stem, p.stderr.strip()[-400:]))
        log(f"  {path.stem:28s} FAILED")
        continue
    m = json.loads(p.stdout.strip().splitlines()[-1])
    null_fields |= {k for k, v in m.items() if v is None}
    ok += 1
    log(f"  {path.stem:28s} ok  wall={m['wall_s']:.2f}s cpu_util={m['cpu_util']:.2f} peak={m['peak_rss_mb']:.0f}MB")

log("")
log(f"{ok} of {ok + len(failed)} programs ran")
for name, err in failed:
    log(f"FAILED {name}:")
    log("    " + err.replace("\n", "\n    "))
log("metrics this machine cannot report (will be empty in the data): " + (", ".join(sorted(null_fields)) or "none"))
log("")
log("Report saved to " + str(ROOT / "check_env_report.txt"))
save()
