# Batch 3: 53 more programs for the classifier (Part 1 only)

These programs are only for the classifier (Part 1). The LLM experiment keeps its current 45 programs, so do NOT
touch llm_runs or the running Groq job. Run the collection on a day when the Groq job is NOT running (timing matters).

1. Unzip into the dataset folder (C:\Users\saiz\Downloads\bottleneck_dataset_batch4\dataset); programs\ gets 53 new files.
2. Check: `dir programs\*.py | measure` should show 122.
3. Plug in, close other apps, then run (about 25-40 min):
   `python collect.py --names-file new_programs_batch3.txt --out results_windows_b3`
4. Send me `results_windows_b3\profiles.csv` and `results_windows_b3\manifest.csv`.

Class balance after this batch (122 programs): cpu 30, memory 29, io 30, mixed 33.
