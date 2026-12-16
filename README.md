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
pip install psutil numpy scikit-learn
```

Then check that your machine can run everything:

```
python check_env.py
```

This tests the imports, tells you which metrics your machine can report, and runs every program once. It writes `check_env_report.txt`. Run it before collecting any data.

## How to use it

### 1. Collect runtime profiles

```
python collect.py
```

Runs every program in `programs/` at scales 1, 2 and 3 (one warm-up run plus three timed repeats each) and writes the results to `results/`:

- `results/manifest.csv` has one row per program.
- `results/profiles.csv` has one row per run.

To write somewhere else, use `--out <folder>`. To run only some programs, put their names in a text file and use `--names-file <file>`.

### 2. Get per-function profiles

```
python profile_functions.py
```

Saves the top functions for each program (scale 2 by default) using cProfile. These runs are separate from the timing runs, because profiling slows programs down.

### 3. Classify the bottlenecks

```
python classify.py --results-dir results
```

Compares a threshold rule, logistic regression, a decision tree, a random forest and gradient boosting (and xgboost if it is installed). Each model is tested on programs it has not seen (leave-one-program-out), and the score is accuracy at scale 2 with a 95% Wilson interval. Output goes to `classifier_results/`, including `predicted_labels_<model>.json`, which holds each model's predictions for the held-out programs.

### 4. Run the LLM experiment

```
python test_api.py     # checks that your API connection works
python pilot.py        # runs the optimization experiment
```

`pilot.py` asks the model to rewrite each slow program under different hints:

| Condition | What the model sees |
|---|---|
| A | the code only |
| B | the code and a summary of its top functions from the profile |
| C | the code and the true bottleneck label |
| D | the code and a deliberately wrong label |
| E | the code and the label predicted by your classifier |

Each rewrite is run and checked. It counts as a success if the output is still correct at scales 1 to 3 and it runs at least 2x faster. You need an API key for your model provider. Run `python pilot.py --help` or read the top of `pilot.py` for its options. Saved model outputs and evaluation tables are in `llm/`.

### 5. Merge results

If you collected data in several runs, `merge_results.py` combines the result folders into one. Check its top lines for its arguments.

## Adding your own programs

A program is one Python file in `programs/`. It has two things: a `META` dictionary and a `workload(scale)` function that does the slow work, doing more of it as `scale` grows. For example:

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

Rules of thumb: the result must be the same every run, the program must only touch a temp folder and localhost, and its name should not hint at why it is slow.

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

## What is in the repo

| Path | What it is |
|---|---|
| `programs/` | The benchmark programs |
| `batches/`, `*_programs*.txt`, `three.txt` | Batches of programs in text form, used by `add_programs.py` |
| `llm/` | Saved LLM outputs and evaluation tables |
| `runner.py` | Runs one workload in a fresh process and prints its metrics as JSON (used by `collect.py`) |
| `collect.py` | Profiles every program |
| `profile_functions.py` | Per-function cProfile summaries |
| `check_env.py` | Checks your machine |
| `classify.py` | Bottleneck classifiers |
| `pilot.py`, `test_api.py` | LLM experiment and API check |
| `add_programs.py`, `validation_report_batch*.csv` | Validating new programs, and the reports for earlier batches |
| `merge_results.py` | Merges result folders |
| `AUTHORS_AND_CHANGES.md` | Who wrote which programs, and edits made |

## About the data

There are 132 programs: 122 small ones and 10 larger ones (118 to 338 lines). Each program has:

- `label`: the intended cause of slowness,
- `resource_class`: the main resource the code uses (`cpu`, `memory`, `io` or `mixed`), decided by reading the code. This is the class the classifier predicts.
- `difficulty`: `obvious` or `subtle`, how visible the cause is from the code.

For every run the harness records wall, user and system time, CPU utilization, peak memory, bytes and call counts for reads and writes, context switches, page faults and system-wide I/O wait.

## Platform notes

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
