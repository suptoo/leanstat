"""Behaviour claimed in the NTTS 2027 paper (Paper 276).

*Fix the slip, explain the method: a data-aware Python assistant for statistical
training.* Each test names the claim it guards, so a change that would make the
paper wrong fails here first.
"""

from __future__ import annotations

import importlib.util
import sys
import warnings
from pathlib import Path

import pandas as pd
import pytest

from learnstat import Session, cli

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks"


def _load_bench(name: str):
    if str(BENCH) not in sys.path:
        sys.path.insert(0, str(BENCH))
    spec = importlib.util.spec_from_file_location(f"_bench_{name}", BENCH / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# -- Advisor: "Notes offer options, not verdicts" ------------------------------

def test_every_note_offers_an_alternative_and_says_when_to_keep_yours(session):
    code = ("from scipy import stats\n"
            "df['income'].mean()\n"
            "df['country'].value_counts().plot.pie()\n"
            "stats.ttest_ind(df[df.group=='a']['score'], df[df.group=='b']['score'])\n"
            "df[['income', 'score']].corr()\n"
            "df.dropna()\n"
            "df['spend'].mean()")
    notes = [s for s in session.check(code, show=False) if s.rule != "unknown_column"]
    assert len(notes) >= 5
    for s in notes:
        assert s.alternative, s.rule
        assert s.keep_if, s.rule


def test_describe_explains_when_the_original_choice_is_right(session):
    session.check("df['income'].mean()", show=False)
    text = session.command("/describe")
    assert "When it is appropriate" in text
    assert "total" in text.lower()  # the mean is right when totals are needed


def test_reject_logs_the_reason_in_the_dataset_memory(session):
    s, = session.check("df['country'].value_counts().plot.pie()", show=False)
    session.command(f"/reject {s.id} the report only needs the top three countries")
    md = session.memory.md_path("survey").read_text(encoding="utf-8")
    assert "the report only needs the top three countries" in md
    assert s.status == "rejected"
    # a rejected note is not raised again for the same code
    assert not session.check("df['country'].value_counts().plot.pie()", show=False)


# -- Recovery: "The original file stays unchanged" -----------------------------

def test_run_never_modifies_the_users_script(tmp_path, monkeypatch, df):
    monkeypatch.setenv("LEARNSTAT_CONFIG", str(tmp_path / "config.json"))
    data = tmp_path / "survey.csv"
    df.to_csv(data, index=False)
    script = tmp_path / "analysis.py"
    source = ("import pandas as pd\n"
              f"df = pd.read_csv({str(data)!r})\n"
              "m = df.groupBy('group')['Score'].median()\n"
              "print(m)\n")
    script.write_text(source, encoding="utf-8")
    before = script.read_bytes()

    code = cli.main(["--no-ai", "--memory-dir", str(tmp_path / "mem"), "run", str(script), "--write-fixed"])

    assert code == 0
    assert script.read_bytes() == before
    fixed = script.with_suffix(".fixed.py").read_text(encoding="utf-8")
    assert "groupby" in fixed and "'score'" in fixed


def test_analytical_errors_are_never_changed(session):
    r = session.executor().run("x = df['spend'].astype(float)")
    assert not r.ok
    assert not any(a.applied for a in r.attempts)


# -- Figure 2: a trainee's script ----------------------------------------------

def test_figure_2_trainee_script(tmp_path):
    bench = _load_bench("trainee_script")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = Session(memory_dir=tmp_path, ai=False, verbose=False, out=lambda *_: None, confirm=lambda q: False)
        s.ns["df"] = s.read_csv(ROOT / "examples" / "survey.csv")
        n_rows = len(s.ns["df"])
        found = s.check(bench.SCRIPT, show=False)
        result = s.executor().run(bench.SCRIPT)

    assert len(found) == 5  # five suggestions before anything ran
    applied = [a for a in result.attempts if a.applied]
    assert len(applied) == 2  # 'Score' -> 'score' and groupBy -> groupby
    assert result.ok
    assert any("NaN" in n and "will not choose for you" in n for n in result.notes)
    assert len(s.ns["df"]) == n_rows  # rows with missing scores are kept


# -- Table 1: generated slips ----------------------------------------------------

@pytest.mark.slow
def test_generated_slips_confirmation_set_has_no_wrong_repairs():
    bench = _load_bench("generated_slips")
    frames = {ds: load() for ds, (load, _, _) in bench.DATASETS.items()}
    cases = bench.build_cases(2028, 9)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        outcomes = pd.Series([bench.run_case(c, frames) for c in cases])
    counted = outcomes[outcomes != "silent"]
    assert (counted == "wrong").sum() == 0
    assert (counted == "correct").mean() >= 0.85
