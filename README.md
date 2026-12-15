# Bottleneck dataset, batch 1 + 2

24 small Python programs with a known cause of slowness, plus a harness that profiles each one.

## Layout
- `programs/` one file per program. Each has `META` (label, difficulty, cause) and `workload(scale)`.
- `runner.py` runs one workload in a fresh process and prints one JSON line of metrics.
  With `--profile <file>` it instead runs the workload under cProfile and saves the top 15 functions.
- `collect.py` runs every program at scales 1, 2, 3 (1 warm-up + 3 repeats each) and writes `results/`.
- `profile_functions.py` writes `results/function_profiles/<program>.txt` (scale 2 by default).
  Profiling slows programs down, so these runs are separate from the timing runs.
- `check_env.py` checks a machine: imports, which metrics it can report, and one run of every program.
  Writes `check_env_report.txt`.
- `results/manifest.csv` one row per program. `results/profiles.csv` one row per run (216 rows).

Reproduce: `python collect.py` then `python profile_functions.py` (about 5 minutes on 2 cores).
Timings depend on the machine. Collect the final data on the same machine that runs the optimization experiment.

## Platforms
Install first: `pip install psutil numpy`. Then run `python check_env.py` before collecting anything.
- **Linux:** every metric is available. `results/` in this folder was collected on Linux.
- **Windows:** `resource`, `os.sync` and iowait do not exist. The runner falls back to psutil, and
  `read_chars`, `write_chars`, `sys_iowait_s`, `major_faults` come out empty. Context switches are voluntary only
  (`invol_ctx` is 0), `minor_faults` counts all page faults, and read/write bytes include cached I/O, so they are not
  comparable with Linux numbers. CPU time has about 15 ms resolution, so `cpu_util` is coarse for runs under 0.1 s.
- **macOS:** `resource` works, but per-process I/O counters are unavailable.
- Do not mix machines in one analysis. Collect everything with `python collect.py --out results_windows` on the laptop,
  and train and test classifiers only on features that machine reports.
- The Windows fallback is tested on Linux only (forced with `BENCH_FORCE_PORTABLE=1`). `check_env.py` on the real
  machine is the actual test.

## Labels
- `label` is the intended cause: cpu, memory, io, db, mixed.
- `resource_class` is the dominant resource the code uses, decided from reading the code, not from measurements.
  It equals `label` except for the four db programs (three are cpu, one is io).
- `difficulty` is obvious or subtle, a judgment about how visible the cause is from the code.

| label | programs | resource_class |
|---|---|---|
| cpu | 6 | cpu |
| memory | 5 | memory |
| io | 5 | io |
| db | 4 | cpu (3), io (1) |
| mixed | 4 | mixed |

## Metrics per run
wall_s, user_s, sys_s, cpu_util, peak_rss_mb, rss_start_mb, read/write bytes, chars and call counts,
voluntary and involuntary context switches, minor and major page faults, system-wide iowait seconds.
Measured inside the process, around the workload only.

## Sanity check (a difficulty check, not a result)
On `resource_class`, a hand-written threshold rule gets about 71% and a random forest tested on unseen programs
(leave-one-program-out) gets about 66%. Cases built to fool simple rules work: `cpu_with_big_ballast` (CPU-bound,
large footprint) and `mem_column_stride` (memory-bound, small footprint). The mixed class is the hardest.

## Known limitations
- Network latency in `io_simulated_network`, `mixed_cpu_io` and the server in `io_localhost_sockets` is simulated with `sleep`.
- Few programs per class (4 to 6), so results are per-program, not per-sample.
- Timing noise on a 2-core VM reaches about 20% (coefficient of variation) for some memory programs.
- `db_*` programs are not separable from cpu or io by resource metrics alone.
- cProfile sees Python-level calls and C functions called from Python (sqlite3, numpy methods), not time inside C code that calls back nothing.
- `cpu_util` can read slightly above 1.0 on very short runs (accounting granularity).
- Profiles in `results/` were collected in a Linux cloud sandbox, not on the final experiment machine, so they are for
  developing the pipeline only. Recollect on the experiment machine.
- Programs that touch disk (`io_*`, `db_commit_per_row`, `mixed_*io*`) behave differently on Windows (NTFS, antivirus scanning),
  so labels still hold but absolute numbers will not match.
- No GPU programs, no py-spy profiles.


## Adding more programs (ChatGPT batches) and checking them
`python add_programs.py batches/*.txt` splits each batch file (programs separated by `# ===== FILE: name.py =====`),
checks every program, and sorts them into `incoming/programs_new` (PASS), `programs_review` (REVIEW) and
`programs_rejected` (REJECT) with `incoming/validation_report.csv`. It RUNS the programs, so use a machine with
nothing important exposed. Static checks: format, imports, dangerous calls, paths outside the temp folder, network
addresses other than localhost, names that hint at the slowness, constant data, near-duplicates. Dynamic checks:
deterministic result, time and memory limits, growth with `scale`, and measured CPU use and memory against the label.
`--install` copies PASS programs into `programs/` (and `--accept-review a,b` the REVIEW ones you decide to keep),
writes `new_programs.txt` and `resource_class_new.json`. Then:
`python collect.py --names-file new_programs.txt --out results_windows_new`.
Review thresholds are heuristics: a REVIEW is a prompt to look, not a verdict.

## Classifier comparison
`pip install scikit-learn` then `python classify.py --results-dir results_windows`. Leave-one-program-out evaluation of a fixed
threshold rule, logistic regression, decision tree, random forest, gradient boosting (and xgboost if installed). Headline is
accuracy over programs at scale 2 with a Wilson 95% interval. Writes `classifier_results/` including
`predicted_labels_<model>.json` (held-out predictions) for condition E.
