# LLM pilot kit

Asks an LLM to optimize the programs under conditions A to E, then checks and times every patch.

| condition | the model sees |
|---|---|
| A | the code only |
| B | the code + measured resource usage + function-level profile |
| C | the code + the true bottleneck label |
| D | the code + a deliberately wrong label (cpu->io, io->memory, memory->cpu, mixed->cpu) |
| E | the code + the label predicted by a classifier (needs `--predicted labels.json`) |

C, D and E use the identical sentence template, so only the label differs. The label comes from `resource_class`
in `results/manifest.csv` (for the db programs that is cpu or io, not "db").

## Setup
`pip install psutil numpy scipy` (scipy is optional but gives the significance test), and set `GROQ_API_KEY`.

## Steps
1. `python llm/pilot.py --dry-run` writes every prompt to `llm_runs/dryrun_prompts/` and estimates tokens. Read a few.
2. `python llm/pilot.py --max-calls 12` makes a small first batch. Look at the token counts it prints.
3. `python llm/pilot.py` runs the rest. It is resumable, and stops cleanly at the daily limit. Run it again next day.
4. `python llm/evaluate.py llm_runs/pilot.jsonl` checks and times each patch (resumable). Takes about 15 s per patch.

## What is checked
- Code extracted from the reply, parsed, and scanned for blocked calls (subprocess, os.system, file deletion, eval, exec).
- Output must be identical to the original at scales 1 and 2 (compared by hash of repr, so floats must match exactly).
- Timing at scale 2: one warm-up, then at least 4 alternating runs of original and patch. "Optimized" means correct,
  at least 1.10x faster by median, and p < 0.05 (one-sided Mann-Whitney U). Without scipy the rule is that every patch
  run is faster than every original run.
- Statuses: ok, wrong_output, blocked, syntax_error, no_code, no_workload, crash, timeout, skipped_work (the patch no longer does the file, SQL or sleep work the original did; checked in a separate untimed run with `--guards`).
- Pilot v2: `python llm/pilot.py --version v2 --results-dir results_windows_v2` uses the 10 rebuilt programs in `new_programs.txt` and the task text that says only the returned value must stay the same.

## Cautions
- The scan is a guard against accidents, not a sandbox. The evaluator runs model-written code on your machine.
- Free-tier limits: about 8,000 tokens per minute and (per a third-party listing) 200,000 tokens per day per model.
- Temperature is 0.7 so repeated samples differ. Every prompt, reply, model name and timestamp is logged.
- The model's reasoning tokens count against the limits. `--reasoning-effort low` reduces them (untested on Groq).
- Profile data in `results/` came from Linux. Recollect on the laptop before the real experiment, because condition B
  shows those numbers to the model.

5. `python llm/analyze.py llm_runs/pilot_eval.csv` summarises the evaluation with metrics fixed in advance: correct rate,
   success (correct and at least 2x), a capped log10 speedup, and a count of "shortcut" patches (1000x or more, almost
   certainly the work was skipped). Conditions are compared paired by program with bootstrap intervals over programs.

## Why raw speedups are not the main result
When the data in a program is constant or can be computed by a formula, a patch can skip the work and report a speedup of
1,000,000x. Averages of such ratios say nothing about optimisation. Judge by success rate and the capped score, and report
shortcut patches separately.

6. `python llm/token_report.py llm_runs/pilot.jsonl --eval llm_runs/pilot_eval.csv` compares token use across conditions from the
   usage numbers already saved with each reply: prompt, completion (includes hidden reasoning), total, latency, and tokens per
   successful patch. Prompt tokens differ by design (B adds the profile), so judge model effort by completion tokens.
