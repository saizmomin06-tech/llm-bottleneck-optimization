"""Run workload(scale) from one file and print {wall_s, digest, n}. Used by evaluate.py.

With --guards it instead counts the file, fsync, SQLite and sleep work the code performs (printed as JSON),
so evaluate.py can reject a patch that returns the right value by skipping that work. Guard runs are
never timed: the audit hook would add overhead.
"""
import hashlib
import importlib.util
import json
import os
import sys
import threading
import time


def install_guards():
    counts = {"file_opens": 0, "fsyncs": 0, "sqlite_exec": 0, "sleeps": 0, "min_sleep_s": None}
    root = os.environ.get("BENCH_TMP", "")
    root = os.path.abspath(root) if root else ""

    def hook(event, args):
        if event == "open" and root:
            path = args[0]
            if isinstance(path, bytes):
                path = os.fsdecode(path)
            if isinstance(path, str) and os.path.abspath(path).startswith(root):
                counts["file_opens"] += 1

    sys.addaudithook(hook)
    real_fsync, real_sleep = os.fsync, time.sleep

    lock = threading.Lock()

    def fsync(fd):
        with lock:
            counts["fsyncs"] += 1
        return real_fsync(fd)

    def sleep(seconds):
        with lock:
            counts["sleeps"] += 1
            m = counts["min_sleep_s"]
            counts["min_sleep_s"] = seconds if m is None else min(m, seconds)
        return real_sleep(seconds)

    os.fsync, time.sleep = fsync, sleep

    # count SQL statements: wrap sqlite3.connect so the connection and its cursors count their execute calls
    import sqlite3
    real_connect = sqlite3.connect

    def bump():
        with lock:
            counts["sqlite_exec"] += 1

    class Cur(sqlite3.Cursor):
        def execute(self, *a, **k):
            bump()
            return super().execute(*a, **k)

        def executemany(self, *a, **k):
            bump()
            return super().executemany(*a, **k)

        def executescript(self, *a, **k):
            bump()
            return super().executescript(*a, **k)

    class Conn(sqlite3.Connection):
        def cursor(self, factory=Cur):
            return super().cursor(factory)

        def execute(self, *a, **k):
            bump()
            return super().execute(*a, **k)

        def executemany(self, *a, **k):
            bump()
            return super().executemany(*a, **k)

        def executescript(self, *a, **k):
            bump()
            return super().executescript(*a, **k)

    def connect(*a, **k):
        k.setdefault("factory", Conn)
        return real_connect(*a, **k)

    sqlite3.connect = connect
    return counts


def main():
    args = [a for a in sys.argv[1:] if a != "--guards"]
    guards = "--guards" in sys.argv[1:]
    path, scale = args[0], int(args[1])
    counts = install_guards() if guards else None
    spec = importlib.util.spec_from_file_location("candidate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    t0 = time.perf_counter()
    result = mod.workload(scale)
    wall = time.perf_counter() - t0
    if guards:
        print(json.dumps(counts))
        return
    r = repr(result)
    print(json.dumps({"wall_s": wall, "digest": hashlib.sha256(r.encode()).hexdigest()[:16], "n": len(r)}))


if __name__ == "__main__":
    main()
