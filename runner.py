"""Run one program's workload(scale) in a fresh process and print one JSON line of metrics.

Usage: python runner.py <program_path> <scale> [--profile <out_file>]

Works on Linux, macOS and Windows. A metric the platform cannot provide is reported as null.
Set BENCH_FORCE_PORTABLE=1 to use the psutil-only code path (used to test it on Linux).
"""
import importlib.util
import json
import os
import sys
import time

import psutil

try:
    import resource  # Unix only
except ImportError:
    resource = None

USE_RESOURCE = resource is not None and os.environ.get("BENCH_FORCE_PORTABLE") != "1"
MB = 2**20


def safe(fn):
    try:
        return fn()
    except (AttributeError, NotImplementedError, psutil.Error):
        return None


def snapshot(proc):
    s = {}
    ct = proc.cpu_times()
    s["user"], s["system"] = ct.user, ct.system
    mi = proc.memory_info()
    s["rss"] = mi.rss
    s["peak_wset"] = getattr(mi, "peak_wset", None)      # Windows only
    s["page_faults"] = getattr(mi, "num_page_faults", None)  # Windows only
    cs = safe(proc.num_ctx_switches)
    s["vol"] = cs.voluntary if cs else None
    s["invol"] = cs.involuntary if cs else None
    io = safe(proc.io_counters)
    for k in ("read_bytes", "write_bytes", "read_count", "write_count", "read_chars", "write_chars"):
        s[k] = getattr(io, k, None) if io else None
    s["iowait"] = getattr(psutil.cpu_times(), "iowait", None)  # Linux only
    s["ru"] = resource.getrusage(resource.RUSAGE_SELF) if USE_RESOURCE else None
    return s


def delta(a, b):
    return None if a is None or b is None else b - a


def main():
    args = sys.argv[1:]
    profile_out = None
    if "--profile" in args:
        i = args.index("--profile")
        profile_out = args[i + 1]
        del args[i:i + 2]
    path, scale = args[0], int(args[1])
    spec = importlib.util.spec_from_file_location("bench_prog", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    if profile_out:
        import cProfile
        import io
        import pstats
        pr = cProfile.Profile()
        pr.enable()
        mod.workload(scale)
        pr.disable()
        buf = io.StringIO()
        pstats.Stats(pr, stream=buf).strip_dirs().sort_stats("tottime").print_stats(15)
        with open(profile_out, "w") as f:
            f.write(buf.getvalue())
        print(json.dumps({"profile": profile_out}))
        return

    proc = psutil.Process()
    s0 = snapshot(proc)
    t0 = time.perf_counter()

    result = mod.workload(scale)

    wall = time.perf_counter() - t0
    s1 = snapshot(proc)

    if USE_RESOURCE:
        r0, r1 = s0["ru"], s1["ru"]
        user = r1.ru_utime - r0.ru_utime
        system = r1.ru_stime - r0.ru_stime
        peak_mb = r1.ru_maxrss / (MB if sys.platform == "darwin" else 1024)  # macOS bytes, Linux KB
        minor = r1.ru_minflt - r0.ru_minflt
        major = r1.ru_majflt - r0.ru_majflt
        vol = r1.ru_nvcsw - r0.ru_nvcsw
        invol = r1.ru_nivcsw - r0.ru_nivcsw
    else:
        user = s1["user"] - s0["user"]
        system = s1["system"] - s0["system"]
        peak = s1["peak_wset"] if s1["peak_wset"] is not None else max(s0["rss"], s1["rss"])
        peak_mb = peak / MB
        minor = delta(s0["page_faults"], s1["page_faults"])
        major = None
        vol = delta(s0["vol"], s1["vol"])
        invol = delta(s0["invol"], s1["invol"])

    out = {
        "wall_s": wall,
        "user_s": user,
        "sys_s": system,
        "cpu_util": (user + system) / wall if wall > 0 else 0.0,
        "peak_rss_mb": peak_mb,
        "rss_start_mb": s0["rss"] / MB,
        "read_bytes": delta(s0["read_bytes"], s1["read_bytes"]),
        "write_bytes": delta(s0["write_bytes"], s1["write_bytes"]),
        "read_chars": delta(s0["read_chars"], s1["read_chars"]),
        "write_chars": delta(s0["write_chars"], s1["write_chars"]),
        "read_count": delta(s0["read_count"], s1["read_count"]),
        "write_count": delta(s0["write_count"], s1["write_count"]),
        "vol_ctx": vol,
        "invol_ctx": invol,
        "minor_faults": minor,
        "major_faults": major,
        "sys_iowait_s": delta(s0["iowait"], s1["iowait"]),
        "result": repr(result)[:80],
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
