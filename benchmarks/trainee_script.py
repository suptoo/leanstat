"""Reproduce Figure 2 of the paper: a beginner's script on examples/survey.csv.

    python benchmarks/trainee_script.py

Prints the suggestions raised before running and the recovery report. Runs
offline with the AI switched off, so the output is deterministic.
"""

import sys
import tempfile
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from learnstat import Session  # noqa: E402

SCRIPT = '''from scipy import stats
print(df["income"].mean())
df["country"].value_counts().plot.pie()
treated = df[df["group"] == "treatment"]["Score"]
control = df[df["group"] == "control"]["score"]
print(stats.ttest_ind(treated, control))
df.groupBy("gender")["income"].median()'''

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    with tempfile.TemporaryDirectory() as tmp:
        s = Session(memory_dir=Path(tmp), ai=False, verbose=False, out=lambda *a: None, confirm=lambda q: False)
        s.ns["df"] = s.read_csv(ROOT / "examples" / "survey.csv")
        found = s.check(SCRIPT, show=False)
        print(f"Before running: {len(found)} suggestions")
        for x in found:
            print(f"  [{x.rule}] {x.title}: {x.problem}")
        print("\nRunning:")
        print(s.executor().run(SCRIPT).report())
