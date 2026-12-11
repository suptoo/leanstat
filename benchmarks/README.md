# Benchmarks for the NTTS 2027 paper

*Fix the slip, explain the method: a data-aware Python assistant for statistical training* (Paper 276).

Everything runs offline with the AI switched off. It needs `pip install -e ".[dev]"`.

| Script | Paper | What it does |
|---|---|---|
| `trainee_script.py` | Figure 2 | Runs a beginner's script on `examples/survey.csv` and prints the suggestions and the recovery report |
| `generated_slips.py` | Section 3.2, Table 1 | Applies one random typing slip to every column name, 26 pandas methods and 8 keyword arguments on three datasets, and compares learnstat's matching rule with three autocorrect rules |
| `datasets.py` | Section 2.2 | The three synthetic datasets: survey, LFS-style extract (HWUSUAL, HWACTUAL, ...), wide indicator table (y2015 to y2024) |

```bash
python benchmarks/trainee_script.py
python benchmarks/generated_slips.py --seed 2027   # development set
python benchmarks/generated_slips.py --seed 2028   # confirmation set, reported in Table 1
```

Results are written to `benchmarks/results/` as a JSON summary and a CSV of every case. The CSV lists every learnstat case and every wrong repair made by any rule.

## How a case is scored

* **correct**: a repair was applied and the statement's result equals the result of the intended statement.
* **wrong**: a repair was applied but the result differs or the statement still fails.
* **refused**: no repair was applied; the error was explained instead.

Slips that produce another valid name are redrawn, so every case raises an error. The ablation swaps only the name-matching rule (`learnstat.recovery.set_matcher`). The executor and the fix validator stay the same. Intervals are 95% Wilson intervals.
