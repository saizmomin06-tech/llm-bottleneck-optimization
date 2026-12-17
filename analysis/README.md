# Analysis scripts

Extra analyses behind the report's tables and discussion. They read the data in the repo (`manifest.csv`, `profiles.csv`, `predictions.csv` and the `llm_runs/` folder), so run them from anywhere:

```
python analysis/a4.py
```

`load.py` is shared by the others. It loads the main and extra LLM runs (122 programs; conditions A to E on the first 45, A, C and D on the rest) and joins them with the program manifest. `python analysis/load.py` prints how many replies were loaded per condition.

| Script | What it prints |
|---|---|
| `a1.py` | How often each strategy appears in the replies (concurrency, numpy, caching and so on), by bottleneck class and condition |
| `a2.py` | Caching share, and how often a reply mentions the label words anywhere (code comments or prose) |
| `a3.py` | Wrong-output rate by class and condition, and by strategy used |
| `a4.py` | Programs grouped by how often code only succeeds (0 to 3 of 3), and how the true and wrong labels change that. Also difficulty by class |
| `a6.py` | Runtime profile of each class at scale 2, and which programs the classifier gets wrong. Needs `predictions.csv` (see the main README) |
| `a7.py` | Laya zero-shot probabilities by true class, and their correlation with the profile features. Reads `llm_runs/laya_raw.json` |
| `a8.py` | Larger-program pilot: program size, prompt and reply length, truncation and success per program. Reads `llm_runs/big.jsonl` and `llm_runs/big_eval.csv` (the first, truncated run) |
| `a9.py` | Median speedup and share at least 2x faster among valid patches, by condition and class |

The headline success rates, the paired bootstrap intervals and the sign tests come from `llm/analyze.py`. See step 4 of the main README.
