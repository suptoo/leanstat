# Contributing to learnstat

Thank you for helping. learnstat follows one rule, and every change should keep it:
**repair the slip, explain the method.** Mechanical mistakes (typos in names, missing imports, unclosed
brackets) may be fixed automatically. Anything that involves a statistical or data decision is explained and
left to the analyst.

## Set up

```bash
git clone https://github.com/suptoo/leanstat && cd leanstat
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Before you open a pull request

```bash
ruff check .                 # lint
mypy                         # type check
pytest -m "not slow"         # fast tests
pytest -m slow               # generated-slip benchmark: must still make zero wrong repairs
```

If you touch `learnstat/recovery.py` or `learnstat/advisor.py`, also run the paper benchmarks and check that the
files in `benchmarks/results/` do not change, or explain why they do:

```bash
python benchmarks/generated_slips.py --seed 2028
python benchmarks/trainee_script.py
git diff --stat benchmarks/results
```

## Adding an advisor rule

1. Write a function `(call, resolver, code) -> Suggestion | None` in `learnstat/advisor.py` and append it to `RULES`.
2. Fill in `alternative`, `rationale` and `keep_if` (when the user's original choice is the right one). Notes offer
   options, not verdicts.
3. Add the concept behind it to `learnstat/knowledge.py`, including when the original method is appropriate, so
   `/describe` and `/alternatives` can explain it.
4. Add a test with a case that should trigger the rule and a clean control that should not.

## Changing error recovery

An automatic repair must be unambiguous and must pass the fix validator: no new side effects, no change to which
variables are assigned, no data-altering calls such as `dropna` or `astype`, and no change of statistical function.
Never edit the user's source file; show the corrected code instead.

## Releasing (maintainer)

1. Update `__version__` in `learnstat/__init__.py`, `version` in `CITATION.cff`, and `CHANGELOG.md`.
2. Publish a GitHub release. The `Publish to PyPI` workflow runs the tests, builds, and uploads with trusted publishing.
