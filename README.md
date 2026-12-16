# Does Telling an LLM Why a Program Is Slow Help It Optimize the Code?

Bottleneck prediction from runtime profiles. CS680 course project, University of Waterloo (MDSAI), December 2026.

Author: Saiz Momin (simomin@uwaterloo.ca)

This repository holds the benchmark programs, the profiling harness, the bottleneck classifier, and the LLM optimization experiments behind the report.

## What the project does

1. **Part 1: classify why a program is slow.** Each program is labeled `cpu`, `memory`, `io` or `mixed` from nine OS-level whole-program runtime features, measured at three input scales (median over repeats).
2. **Part 2: test whether the label helps an LLM optimize the code.** An LLM (gpt-oss-120b on Groq) rewrites a slow program with or without a bottleneck label. A rewrite counts as a success only if its output is correct at scales 1 to 3 and it is at least 2x faster.

## Key results

**Part 1: bottleneck classification** (132 programs, leave-one-program-out, scale 2)

| Method | Correct | Accuracy |
|---|---|---|
| Random forest on 9 profile features | 124 / 132 | 94% (95% Wilson interval 0.88 to 0.97), macro-F1 0.93 |
| Hand-written threshold rule | 107 / 132 | 81% |
| Majority class | 35 / 132 | 27% |
| Laya, zero-shot (not fine-tuned) | n/a | about 25% |

Grouping programs by code similarity (TF-IDF, threshold 0.3, 99 groups) leaves the random forest at 124 / 132.

**Part 2: LLM optimization** (122 programs, 3 samples each, temperature 0.7)

| Condition | What the model sees | Success rate |
|---|---|---|
| A | Code only | 63.9% |
| C | Code + true bottleneck label | 65.8% |
| D | Code + deliberately wrong label | 55.2% |

Pooled differences, in percentage points: true label vs code only +1.9, wrong label vs true label -10.7, wrong label vs code only -8.7. Conditions B (code + top-8-function profile summary) and E (code + the classifier's predicted label) were run on the first 45 programs only. A correct label adds little over the code alone, but a wrong label hurts. The report gives confidence intervals (paired program-level bootstrap) and sign tests.

A pilot on 9 larger programs (118 to 338 lines) is suggestive only and is too small for firm conclusions.

## Experimental conditions

- **A:** code only
- **B:** code + top-8-function profile summary
- **C:** code + true bottleneck label
- **D:** code + wrong label from a fixed map (cpu to "I/O-bound", memory to "CPU-bound", io to "memory-bound", mixed to "CPU-bound")
- **E:** code + the classifier's predicted label

## Repository layout

| Path | Contents |
|---|---|
| `programs/` | Benchmark programs, one file per program. Each defines `META` (label, difficulty, cause) and `workload(scale)`. |
| `batches/` and the `*_programs*.txt`, `three.txt` files | Program batches in text form, split by `# ===== FILE: name.py =====` markers. |
| `llm/` | LLM experiment outputs and evaluation tables. |
| `runner.py` | Runs one workload in a fresh process and prints one JSON line of metrics. With `--profile <file>` it runs the workload under cProfile and saves the top 15 functions. |
| `collect.py` | Runs every program at scales 1, 2, 3 (1 warm-up + 3 repeats each) and writes `results/`. |
| `profile_functions.py` | Writes per-program function profiles (scale 2 by default). Profiling slows programs down, so these runs are separate from the timing runs. |
| `check_env.py` | Checks a machine: imports, which metrics it can report, and one run of every program. Writes `check_env_report.txt`. |
| `add_programs.py` | Validates new program batches (see below). |
| `validation_report_batch2.csv`, `validation_report_batch3.csv` | Validation reports for batches 2 and 3. |
| `merge_results.py` | Merges result folders from separate collection runs. |
| `classify.py` | Classifier comparison (see below). |
| `pilot.py` | LLM optimization experiment runner. |
| `test_api.py` | Quick check of the LLM API connection. |
| `AUTHORS_AND_CHANGES.md` | Who wrote which programs, and edits made to them. |
| `NEXT_STEPS*.md` | Working notes from the project. |

## Quick start

```
pip install psutil numpy scikit-learn
python check_env.py                       # check this machine first
python collect.py                         # profile every program at scales 1, 2, 3
python profile_functions.py               # per-function cProfile summaries
python classify.py --results-dir results  # classifier comparison
```

Collecting takes about 5 minutes on 2 cores for the original 24 programs, and longer for the full set. Timings depend on the machine. Collect all data on the machine that runs the optimization experiment, and do not mix machines in one analysis.

The LLM experiments are run with `pilot.py` and need an API key for the model provider. Run `python test_api.py` first to check the connection, and see the top of `pilot.py` for its options.

## Data

132 programs: 122 small programs plus 10 larger programs (118 to 338 lines) used in the pilot.

Programs were written with LLM assistance. Claude wrote all 122 small programs and six of the ten larger ones. ChatGPT wrote the other four larger programs, with documented edits. See `AUTHORS_AND_CHANGES.md` for details.

Labels:

- `label` is the intended cause of slowness.
- `resource_class` is the dominant resource the code uses (`cpu`, `memory`, `io`, `mixed`), decided from reading the code, not from measurements. It is the class used in the experiments. Early programs labeled `db` are mapped to `cpu` or `io` here.
- `difficulty` is `obvious` or `subtle`, a judgment about how visible the cause is from the code.

Metrics recorded per run: wall_s, user_s, sys_s, cpu_util, peak_rss_mb, rss_start_mb, read/write bytes, chars and call counts, voluntary and involuntary context switches, minor and major page faults, and system-wide iowait seconds. They are measured inside the process, around the workload only.

## Adding and validating new programs

```
python add_programs.py batches/*.txt
```

This splits each batch file into programs, checks every program, and sorts them into `incoming/programs_new` (PASS), `programs_review` (REVIEW) and `programs_rejected` (REJECT), with `incoming/validation_report.csv`. It **runs** the programs, so use a machine with nothing important exposed.

- Static checks: format, imports, dangerous calls, paths outside the temp folder, network addresses other than localhost, names that hint at the slowness, constant data, near-duplicates.
- Dynamic checks: deterministic result, time and memory limits, growth with `scale`, and measured CPU use and memory against the label.
- `--install` copies PASS programs into `programs/`, and `--accept-review a,b` keeps REVIEW programs you decide to accept. Review thresholds are heuristics: a REVIEW is a prompt to look, not a verdict.
- Then collect the new programs with `python collect.py --names-file new_programs.txt --out <folder>`.

## Classifier comparison

`python classify.py --results-dir <results folder>` runs leave-one-program-out evaluation of a fixed threshold rule, logistic regression, a decision tree, a random forest, gradient boosting (and xgboost if installed). The headline number is accuracy over programs at scale 2 with a Wilson 95% interval. It writes `classifier_results/`, including `predicted_labels_<model>.json` (held-out predictions) used for condition E.

## Platforms

Run `python check_env.py` before collecting anything.

- **Linux:** every metric is available.
- **Windows:** `resource`, `os.sync` and iowait do not exist. The runner falls back to psutil, and `read_chars`, `write_chars`, `sys_iowait_s`, `major_faults` come out empty. Context switches are voluntary only, `minor_faults` counts all page faults, and read/write bytes include cached I/O, so they are not comparable with Linux numbers. CPU time has about 15 ms resolution, so `cpu_util` is coarse for runs under 0.1 s. The Windows fallback was tested on Linux only (forced with `BENCH_FORCE_PORTABLE=1`).
- **macOS:** `resource` works, but per-process I/O counters are unavailable.

Train and test classifiers only on features that the same machine reports.

## Limitations

- One LLM (gpt-oss-120b) and one hardware setup.
- The wrong-label condition is a worst case, not a typical classifier error.
- The larger-program pilot is small (9 analyzed programs). Its first run was truncated by the output token limit (36 of 120 calls), and 26 of those calls were rerun with a higher limit.
- Programs are small and synthetic, so results may not carry over to real codebases.
- Network latency in `io_simulated_network`, `mixed_cpu_io` and the server in `io_localhost_sockets` is simulated with `sleep`.
- Timing noise on a 2-core VM reaches about 20% (coefficient of variation) for some memory programs.
- cProfile sees Python-level calls and C functions called from Python (sqlite3, numpy methods), not time inside C code.
- `cpu_util` can read slightly above 1.0 on very short runs (accounting granularity).
- Programs that touch disk behave differently on Windows (NTFS, antivirus scanning), so labels still hold but absolute numbers will not match.
- No GPU programs and no py-spy profiles.

## Use of AI tools

Claude (Anthropic) was used to help refine and format the report, and to help with the experimental design, dataset preparation, and code. Claude wrote the benchmark programs listed above, and ChatGPT wrote four of the larger pilot programs. The author performed the measurements and analysis and is responsible for the results, conclusions, and content of this work.
