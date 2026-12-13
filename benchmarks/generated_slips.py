"""Generated-slip benchmark and matching-rule ablation (paper, Section 3.2 and Table 1).

One random typing slip (deletion, insertion, substitution, adjacent swap, or a
change of case or separator) is applied to a target name in a statement that
otherwise runs. Targets are every column name of three datasets, 26 common
pandas methods and 8 keyword arguments. A repair counts as correct only if the
repaired statement reproduces the result of the intended statement.

Outcomes per case:
  correct  the statement ran and its result equals the intended result
  wrong    a repair was applied but the result differs or the statement still fails
  refused  no repair was applied; the error was explained instead

The ablation replaces learnstat's matching rule (recovery.set_matcher) with three
plain autocorrect rules; executor and fix validator are unchanged.

    python benchmarks/generated_slips.py --seed 2027          # development set
    python benchmarks/generated_slips.py --seed 2028          # confirmation set
"""

from __future__ import annotations

import argparse
import difflib
import json
import math
import random
import string
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from datasets import DATASETS  # noqa: E402

from learnstat import recovery  # noqa: E402
from learnstat.recovery import Executor  # noqa: E402

N, C = "{N}", "{C}"

METHODS = [  # (method, template); {m} is replaced by the (possibly slipped) method name
    ("groupby", "r = df.{m}('{C}')['{N}'].mean()"),
    ("describe", "r = df['{N}'].{m}()"),
    ("mean", "r = df['{N}'].{m}()"),
    ("median", "r = df['{N}'].{m}()"),
    ("sum", "r = df['{N}'].{m}()"),
    ("std", "r = df['{N}'].{m}()"),
    ("var", "r = df['{N}'].{m}()"),
    ("min", "r = df['{N}'].{m}()"),
    ("max", "r = df['{N}'].{m}()"),
    ("count", "r = df['{N}'].{m}()"),
    ("nunique", "r = df['{C}'].{m}()"),
    ("unique", "r = df['{C}'].{m}()"),
    ("value_counts", "r = df['{C}'].{m}()"),
    ("head", "r = df['{N}'].{m}()"),
    ("tail", "r = df['{N}'].{m}()"),
    ("abs", "r = df['{N}'].{m}()"),
    ("round", "r = df['{N}'].{m}()"),
    ("cumsum", "r = df['{N}'].{m}()"),
    ("quantile", "r = df['{N}'].{m}(0.9)"),
    ("idxmax", "r = df['{N}'].{m}()"),
    ("idxmin", "r = df['{N}'].{m}()"),
    ("isna", "r = df['{N}'].{m}()"),
    ("sort_values", "r = df['{N}'].{m}()"),
    ("rank", "r = df['{N}'].{m}()"),
    ("mode", "r = df['{C}'].{m}()"),
    ("mod", "r = df['{N}'].{m}(2)"),
]

KEYWORDS = [  # (keyword, template); {k} is replaced by the (possibly slipped) keyword
    ("normalize", "r = df['{C}'].value_counts({k}=True)", "value_counts"),
    ("ascending", "r = df['{N}'].sort_values({k}=False)", "sort_values"),
    ("decimals", "r = df['{N}'].round({k}=1)", "round"),
    ("ddof", "r = df['{N}'].std({k}=0)", "std"),
    ("skipna", "r = df['{N}'].mean({k}=False)", "mean"),
    ("numeric_only", "r = df.mean({k}=True)", None),
    ("dropna", "r = df['{C}'].value_counts({k}=False)", "value_counts"),
    ("percentiles", "r = df['{N}'].describe({k}=[0.1, 0.9])", "describe"),
]

OPS = ["delete", "insert", "substitute", "swap", "case", "separator"]


def slip(word: str, rng: random.Random, identifier: bool) -> str:
    op = rng.choice(OPS)
    letters = string.ascii_lowercase
    i = rng.randrange(len(word))
    if op == "delete" and len(word) > 1:
        return word[:i] + word[i + 1:]
    if op == "insert":
        return word[:i] + rng.choice(letters) + word[i:]
    if op == "substitute":
        return word[:i] + rng.choice([c for c in letters if c != word[i].lower()]) + word[i + 1:]
    if op == "swap" and len(word) > 1:
        i = rng.randrange(len(word) - 1)
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    if op == "case":
        alpha = [j for j, c in enumerate(word) if c.isalpha()]
        if alpha:
            j = rng.choice(alpha)
            return word[:j] + word[j].swapcase() + word[j + 1:]
    if op == "separator" and "_" in word:
        if identifier:  # camelCase or run-together: sort_values -> sortValues / sortvalues
            parts = word.split("_")
            return rng.choice([parts[0] + "".join(p.title() for p in parts[1:]), "".join(parts)])
        return word.replace("_", rng.choice([" ", "-", ""]))
    return slip(word, rng, identifier)  # op not applicable to this word: draw again


def same(a, b) -> bool:
    try:
        if isinstance(a, (pd.Series, pd.DataFrame)) or isinstance(b, (pd.Series, pd.DataFrame)):
            return type(a) is type(b) and a.equals(b)
        if hasattr(a, "__array__") and not np.isscalar(a):  # ndarray or pandas extension array
            if type(a) is not type(b):
                return False
            return pd.Series(np.asarray(a, dtype=object)).equals(pd.Series(np.asarray(b, dtype=object)))
        if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
            return True
        return bool(a == b)
    except Exception:  # noqa: BLE001
        return False


def build_cases(seed: int, reps: int) -> list[dict]:
    rng = random.Random(seed)
    cases = []
    for ds, (load, num, cat) in DATASETS.items():
        df = load()
        def fill(t: str, num: str = num, cat: str = cat) -> str:
            return t.replace(N, num).replace(C, cat)

        series_attrs = set(dir(df[num])) | set(dir(df))
        targets = [("column", col, f"r = df[{col!r}]", None) for col in df.columns]
        targets += [("method", m, fill(t), None) for m, t in METHODS]
        targets += [("keyword", k, fill(t), f) for k, t, f in KEYWORDS]
        for kind, name, template, _func in targets:
            for _ in range(reps):
                for _try in range(50):
                    bad = slip(name, rng, identifier=kind != "column")
                    if kind == "column":
                        valid = bad not in map(str, df.columns)
                        code = f"r = df[{bad!r}]"
                        good = template
                    elif kind == "method":
                        valid = bad.isidentifier() and bad not in series_attrs
                        code, good = template.format(m=bad), template.format(m=name)
                    else:
                        valid = bad.isidentifier() and bad != name
                        code, good = template.format(k=bad), template.format(k=name)
                    if valid and bad != name:
                        break
                cases.append({"dataset": ds, "kind": kind, "target": name, "slip": bad,
                              "code": code, "intended": good})
    return cases


def run_case(case: dict, frames: dict) -> str:
    df = frames[case["dataset"]]
    ns_ok = {"pd": pd, "np": np, "df": df.copy()}
    exec(case["intended"], ns_ok)
    ns = {"pd": pd, "np": np, "df": df.copy()}
    res = Executor(ns, confirm=lambda q: False).run(case["code"])
    if not res.attempts:
        return "silent" if res.ok else "refused"
    applied = any(a.applied for a in res.attempts)
    if res.ok and same(ns.get("r"), ns_ok["r"]):
        return "correct" if applied else "refused"
    return "wrong" if applied else "refused"


def _ratio(w, c):
    return difflib.SequenceMatcher(None, w, c).ratio()


MATCHERS = {
    "learnstat": None,
    "Best match above 0.75": lambda w, cands: (difflib.get_close_matches(w, cands, n=1, cutoff=0.75) or [None])[0],
    "difflib default (0.6)": lambda w, cands: (difflib.get_close_matches(w, cands, n=1) or [None])[0],
    "Always the nearest name": lambda w, cands: max((c for c in cands if c != w), key=lambda c: _ratio(w, c), default=None),
}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=2028)
    ap.add_argument("--reps", type=int, default=9, help="slips per target name")
    ap.add_argument("--out", type=Path, default=Path(__file__).with_name("results"))
    args = ap.parse_args()
    warnings.simplefilter("ignore")
    frames = {ds: load() for ds, (load, _, _) in DATASETS.items()}
    cases = build_cases(args.seed, args.reps)
    summary, details = {}, []
    for label, matcher in MATCHERS.items():
        recovery.set_matcher(matcher)
        try:
            outcomes = [run_case(c, frames) for c in cases]
        finally:
            recovery.set_matcher(None)
        counted = [(c, o) for c, o in zip(cases, outcomes) if o != "silent"]
        n = len(counted)
        tot = Counter(o for _, o in counted)
        by = defaultdict(Counter)
        for c, o in counted:
            by[("kind", c["kind"])][o] += 1
            by[("dataset", c["dataset"])][o] += 1
        lo, hi = wilson(tot["wrong"], n)
        summary[label] = {
            "cases": n, "silent_excluded": outcomes.count("silent"),
            "correct": tot["correct"], "wrong": tot["wrong"], "refused": tot["refused"],
            "correct_pct": round(100 * tot["correct"] / n, 1), "wrong_ci95_pct": [round(100 * lo, 1), round(100 * hi, 1)],
            "by": {f"{a}:{b}": dict(v) for (a, b), v in sorted(by.items())},
        }
        details += [{**c, "matcher": label, "outcome": o} for c, o in zip(cases, outcomes)
                    if o == "wrong" or label == "learnstat"]
    args.out.mkdir(exist_ok=True)
    (args.out / f"seed{args.seed}_summary.json").write_text(json.dumps(summary, indent=2))
    pd.DataFrame(details).to_csv(args.out / f"seed{args.seed}_cases.csv", index=False)
    print(f"Seed {args.seed}: {len(cases)} generated cases on {len(DATASETS)} datasets\n")
    print(f"{'Matching rule':26}{'Correct repairs (%)':>22}{'Wrong repairs (95% CI)':>28}{'Refused':>10}")
    for label, s in summary.items():
        lo, hi = s["wrong_ci95_pct"]
        print(f"{label:26}{s['correct']:>12,} ({s['correct_pct']:.1f}){s['wrong']:>12} ({lo:.1f} to {hi:.1f}%){s['refused']:>10}")
    ls = summary["learnstat"]["by"]
    print("\nlearnstat by target type and dataset (correct / cases):")
    for k, v in ls.items():
        tot = sum(v.values())
        print(f"  {k:22} {v.get('correct', 0):>5} / {tot:<5} ({100 * v.get('correct', 0) / tot:.1f}%)  wrong={v.get('wrong', 0)}")


if __name__ == "__main__":
    main()
