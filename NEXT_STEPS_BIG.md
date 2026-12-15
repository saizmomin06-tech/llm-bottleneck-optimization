# Big-program pilot: 10 programs (what to do on the laptop)

Unzip into your `dataset` folder. The 10 files go into `programs\`; the list and the notes sit next to `collect.py`.
Do this AFTER `evaluate.py` on extra.jsonl has finished (timings are sensitive to other work).
Plug the laptop in and close other apps (the frame pipeline uses about 800 MB). About 45 minutes in all.

1. `python collect.py --names-file big_programs.txt --out results_windows_big`
2. `python profile_functions.py 2 --names-file big_programs.txt --out results_windows_big\function_profiles`
3. Send me `results_windows_big\profiles.csv` and `results_windows_big\manifest.csv`.

Do NOT start the Groq run yet; I will check the profiles against the labels first and then give you one command.
Who wrote what and what was changed: see AUTHORS_AND_CHANGES.md.
