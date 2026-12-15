# Batch 2: 35 new programs (what to do on the laptop)

Unzip into your `dataset` folder (programs/ gets 35 new files; `pilot.py` goes to `llm/`, replacing the old one;
the rest are new files next to collect.py). Plug the laptop in and close other apps before step 2.

1. `python add_programs.py batches/batch1.txt batches/batch2_mem.txt batches/batch2_io.txt batches/batch2_mixed.txt --out-dir incoming_laptop`
   (about 8 min; optional, but it re-checks the programs on the real machine. REVIEW notes about "no seeded random data"
   and "more than 2 sleep programs" are expected and fine. Anything marked REJECT or a crash: tell me the name.)
2. `python collect.py --names-file new_programs_batch2.txt --out results_windows_new` (about 25 min)
3. `python profile_functions.py 2 --names-file new_programs_batch2.txt --out results_windows_new\function_profiles`
4. `python merge_results.py results_windows results_windows_new --out results_windows_all`
5. `python classify.py --results-dir results_windows_all --primary random_forest`
   Do step 5 only after deciding which model supplies condition E labels (random_forest is the default here); do not
   switch after seeing results.
6. Send me `results_windows_new\profiles.csv`, `manifest.csv`, and the full printout of step 5.

Experiment set: `full_programs.txt` = 45 programs (10 pilot-2 programs + these 35): cpu 13, memory 11, io 10, mixed 9,
db 2 (db counts as cpu or io by resource_class). The classifier trains and is tested on every program in
results_windows_all (leave-one-program-out), the LLM runs only on the 45.

Notes
- The cpu thresholds in classify.py's `rule` are frozen (file hash 06ad88492b82d754 start). The 35 new programs are the first
  data they have not been tuned on, so the rule's new accuracy is a real held-out number.
- About half the io and mixed programs wait with `time.sleep` (simulated latency); say so in the report.
- Several io/mixed programs rely on fsync, which is nearly free on my Linux sandbox. Their measured CPU use on your laptop
  may differ; I will check measured behaviour against labels once I see your data, and drop any program that does not
  behave like its label.
- On Windows with Python older than 3.11, `time.sleep(0.004)` can take about 15 ms, so the sleeping programs run longer.
  Harmless for results, but runs may take a few more minutes.
