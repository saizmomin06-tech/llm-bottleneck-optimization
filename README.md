# LLM Bottleneck Optimization

Tools for answering one question: **does telling an LLM why a program is slow help it make the program faster?**

This repo lets you:

- profile small Python programs and record how they use CPU, memory and disk,
- train a classifier that labels each program's bottleneck (`cpu`, `memory`, `io` or `mixed`),
- ask an LLM to speed up the programs with or without a bottleneck hint, and check whether the result is correct and faster,
- add your own programs to the benchmark.

## Results at a glance

- A random forest on nine runtime features classifies the bottleneck correctly for 124 of 132 programs (94%).
- Giving an LLM the true bottleneck label barely changes how often its rewrite succeeds (63.9% with code only, 65.8% with the label). A deliberately wrong label lowers it to 55.2%.

## Setup

You need Python 3.

```
pip install -r requirements.txt
python check_env.py
```

`check_env.py` tests the imports, tells you which metrics your machine can report, and runs every program once. It writes `check_env_report.txt`. Run it before collecting any data.

## What is in the repo

| Path | What it is |
|---|---|
| `programs/` | The 132 benchmark programs, one file per program (122 small ones and 10 larger ones: `bigapp_*` and `chatgpt_*`) |
| `batches/` | The small programs in text batches, used by `add_programs.py` |
| `big_programs.txt`, `extra_programs.txt`, `full_programs.txt`, `new_programs*.txt` | More program batches in text form |
| `manifest.csv` | One row per program: label, difficulty, cause, resource class |
| `profiles.csv` | One row per profiling run (132 programs x 3 scales x 3 repeats = 1,188 rows) |
| `predictions.csv`, `predicted_labels_random_forest.json` | Classifier output: held-out predictions for every program |
| `llm/` | The LLM experiment code: prompts, Groq client, runner, evaluator, analysis and token report |
| `llm_runs/` | Saved model outputs and evaluation tables |
| `analysis/` | Extra analysis scripts (see `analysis/README.md`) |
| `runner.py`, `collect.py`, `profile_functions.py`, `check_env.py` | Profiling harness |
| `classify.py` | Bottleneck classifiers |
| `add_programs.py` | Checks new programs before they are added |
| `merge_results.py` | Merges result folders from separate collection runs |
| `laya_zero_shot_orders.py` | Zero-shot test of the Laya model on the profiles |
| `test_api.py` | Quick check of the LLM API connection |
| `validation_report_batch2.csv`, `validation_report_batch3.csv` | Validation reports for batches 2 and 3 |
| `AUTHORS_AND_CHANGES.md` | Who wrote which programs, and edits made |

`llm_runs/` contents:

| File | What it holds |
|---|---|
| `main.jsonl`, `main_eval.csv` | Main run: the first 45 programs under all five conditions (A to E), with the model replies and the evaluation of each |
| `extra.jsonl`, `extra_eval.csv` | The other 77 programs under conditions A, C and D (together with the main run, all 122 programs) |
| `big.jsonl`, `big_eval.csv` | Larger-program pilot, first run (some replies were cut off by the output token limit) |
| `big_rerun.jsonl`, `big_rerun_eval.csv` | The calls that were cut off, rerun with a higher limit |
| `laya_raw.json`, `laya_raw_orders.json` | Raw Laya outputs |

## How to use it

### 1. Collect runtime profiles

```
python collect.py
```

Runs every program in `programs/` at scales 1, 2 and 3 (one warm-up run plus three timed repeats each) and writes `results/manifest.csv` and `results/profiles.csv`. Use `--out <folder>` to write somewhere else, and `--names-file <file>` to run only the programs named in a text file. The data already in this repo is the result of this step on all 132 programs.

### 2. Get per-function profiles

```
python profile_functions.py
```

Saves the top functions for each program (scale 2 by default) using cProfile. These runs are separate from the timing runs, because profiling slows programs down.

### 3. Classify the bottlenecks

```
python classify.py --results-dir . --out .
```

This reads `manifest.csv` and `profiles.csv` from the folder you give it. It compares a threshold rule, logistic regression, a decision tree, a random forest and gradient boosting (and xgboost if installed). Each model is tested on programs it has not seen (leave-one-program-out), and the score is accuracy at scale 2 with a 95% Wilson interval. With `--out .` it writes `predictions.csv` and `predicted_labels_random_forest.json` next to the code, and a report, `classifier_report.txt`. The random forest gets 124 of 132 programs right.

### 4. Run the LLM experiment

The code is in `llm/` and the saved outputs are in `llm_runs/`. You need `pip install scipy` (optional, for the significance test) and a Groq API key:

```
export GROQ_API_KEY=your-key-here     # on Windows: set GROQ_API_KEY=your-key-here
python test_api.py                    # check the connection first
```

The experiment asks the model to rewrite each slow program under different hints:

| Condition | What the model sees |
|---|---|
| A | the code only |
| B | the code, the measured resource usage and a function-level profile |
| C | the code and the true bottleneck label |
| D | the code and a deliberately wrong label (cpu to "I/O-bound", memory to "CPU-bound", io to "memory-bound", mixed to "CPU-bound") |
| E | the code and the label predicted by the classifier (needs `--predicted predicted_labels_random_forest.json`) |

C, D and E use the same sentence template, so only the label differs. Run it in steps:

```
python llm/pilot.py --results-dir . --dry-run          # writes every prompt to llm_runs/dryrun_prompts/, estimates tokens, no API calls
python llm/pilot.py --results-dir . --max-calls 12     # a small first batch
python llm/pilot.py --results-dir . --programs all     # the rest (resumable, stops at the daily limit)
python llm/evaluate.py llm_runs/pilot.jsonl            # checks and times every patch (resumable, about 15 s per patch)
python llm/analyze.py llm_runs/pilot_eval.csv          # success rates and bootstrap intervals
```

`pilot.py` options:

| Option | Meaning |
|---|---|
| `--results-dir` | Folder with `manifest.csv` and `profiles.csv`. The default is `results/`, so use `--results-dir .` in this repo |
| `--programs` / `--programs-file` | Program names, `all`, or a text file with one name per line. The default is a 10-program pilot |
| `--conditions` | Conditions to run. The default is `A B C D`. Use `--conditions A B C D E` for all five |
| `--predicted` | JSON of predicted labels for condition E, for example `predicted_labels_random_forest.json` |
| `--samples` | Samples per program and condition (default 3) |
| `--out` | Output file (default `llm_runs/pilot.jsonl`) |
| `--model`, `--temperature`, `--max-tokens` | Defaults: `openai/gpt-oss-120b`, 0.7, 2500 |
| `--max-calls`, `--dry-run` | Stop after N new calls, or only write the prompts |

Every call is appended to the output file as soon as it finishes. If you run the same command again, finished calls are skipped, so an interrupted run can be resumed.

What `evaluate.py` checks:

- The code is extracted from the reply, parsed, and scanned for blocked calls (subprocess, os.system, file deletion, eval, exec).
- The patch's output must match the original's. The timing run uses one warm-up and then alternating runs of the original and the patch. A patch counts as a success if it is correct and at least 2x faster.
- Statuses: `ok`, `wrong_output`, `blocked`, `syntax_error`, `no_code`, `no_workload`, `crash`, `timeout`, `skipped_work` (the patch no longer does the file, SQL or sleep work the original did).

**Caution:** the scan guards against accidents, it is not a sandbox. The evaluator runs model-written code on your machine, so run it somewhere safe.

Other notes:

- The temperature is 0.7, so repeated samples differ. Every prompt, reply, model name and timestamp is logged.
- The model's hidden reasoning tokens count against the provider's limits. Free-tier limits are low (about 8,000 tokens per minute), and the runner stops cleanly at the daily limit.
- A very large speedup (1000x or more) usually means the patch skipped the work, so judge by success rate, not by raw speedup ratios.
- If replies get cut off by the output token limit, `python llm/rerun_truncated.py` reruns only those calls with a higher limit (6000 by default) and appends them to `llm_runs/big_rerun.jsonl`. Then evaluate that file as above. This is how the larger-program pilot was repaired.
- `python llm/token_report.py llm_runs/<run>.jsonl --eval llm_runs/<run>_eval.csv` compares token use across conditions.

### 5. Extra analyses

```
python analysis/a4.py
```

See `analysis/README.md` for what each script shows.

## Adding your own programs

A program is one Python file in `programs/`. It has a `META` dictionary and a `workload(scale)` function that does the slow work, doing more of it as `scale` grows. For example:

```python
META = {
    "label": "cpu",            # cpu, memory, io or mixed
    "difficulty": "obvious",   # obvious or subtle
    "cause": "nested loops recompute the same sums",
}

def workload(scale):
    n = 200 * scale
    total = 0
    for i in range(n):
        for j in range(n):
            total += (i * j) % 7
    return total
```

Rules of thumb: the result must be the same every run, the program must use only the standard library and numpy, it must only touch a temp folder and localhost, and its name should not hint at why it is slow.

To check a batch of new programs before adding them:

```
python add_programs.py batches/*.txt
```

Batch files hold several programs separated by lines like `# ===== FILE: name.py =====`. The script splits them, checks each one, and sorts them into `incoming/programs_new` (pass), `incoming/programs_review` (look at them yourself) and `incoming/programs_rejected` (fail). It writes `incoming/validation_report.csv`.

- It **runs** the programs, so use a machine with nothing important on it.
- Static checks: format, imports, dangerous calls, paths outside the temp folder, network addresses other than localhost, names that give away the slowness, constant data, near-duplicates.
- Dynamic checks: same result every run, time and memory limits, growth with `scale`, and measured CPU use and memory compared with the label.
- `--install` copies passing programs into `programs/`. `--accept-review a,b` also keeps the review programs you name. A review is a prompt to look, not a verdict.

Then collect profiles for the new programs only:

```
python collect.py --names-file new_programs.txt --out <folder>
```

## About the data

There are 132 programs: 122 small ones and 10 larger ones (118 to 338 lines). Who wrote which is in `AUTHORS_AND_CHANGES.md`. Each program has:

- `label`: the intended cause of slowness,
- `resource_class`: the main resource the code uses (`cpu`, `memory`, `io` or `mixed`), decided by reading the code. This is the class the classifier predicts. Programs labeled `db` are mapped to `cpu` or `io` here.
- `difficulty`: `obvious` or `subtle`, how visible the cause is from the code.

For every run the harness records wall, user and system time, CPU utilization, peak memory, bytes and call counts for reads and writes, context switches, page faults and system-wide I/O wait.

## Platform notes

Run `python check_env.py` before collecting anything.

- **Linux:** all metrics are available.
- **Windows:** some metrics do not exist (I/O wait, major page faults, read and write character counts), and the rest are measured differently, so do not compare numbers with Linux. CPU time is coarse for runs under 0.1 s.
- **macOS:** works, but per-process I/O counters are unavailable.

Timings depend on your machine. Collect all your data on one machine, and train and test classifiers only on features that machine reports.

## Known limits

- Results come from one LLM (gpt-oss-120b) and one hardware setup.
- The programs are small and synthetic, and some network delays are simulated with `sleep`.
- Timing noise on a 2-core machine can reach about 20% for some memory programs.
- cProfile shows Python-level calls, not time spent inside C code.
- No GPU programs.
