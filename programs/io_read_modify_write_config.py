"""Apply a long generated list of setting changes to a JSON settings file and report the final settings digest."""
import hashlib
import json
import os
import tempfile

META = {"label": "io", "difficulty": "subtle", "cause": "the settings file is read, changed, rewritten and forced to disk again for every single change instead of applying all changes first"}


def change_list(n):
    return [("opt%03d" % (i % 40), (i * 37) % 1000) for i in range(n)]


def apply_change(path, key, value):
    with open(path, "r") as f:
        settings = json.load(f)
    settings[key] = value
    with open(path, "w") as f:
        json.dump(settings, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "settings.json")
        with open(path, "w") as f:
            json.dump({"opt%03d" % i: 0 for i in range(40)}, f)
        for key, value in change_list(120 * scale):
            apply_change(path, key, value)
        with open(path, "rb") as f:
            data = f.read()
    return hashlib.sha256(data).hexdigest()[:16]
