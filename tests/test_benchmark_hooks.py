import difflib

from learnstat import recovery


def run(session, code):
    return session.executor().run(code)


def test_every_advisor_note_says_when_to_keep_the_original(session):
    code = ("from scipy import stats\n"
            "df['income'].mean()\n"
            "df['country'].value_counts().plot.pie()\n"
            "stats.ttest_ind(df[df.group=='a']['score'], df[df.group=='b']['score'])\n"
            "df.dropna()")
    found = [s for s in session.check(code, show=False) if s.rule != "unknown_column"]
    assert found
    assert all(s.keep_if for s in found)
    skew = next(s for s in found if s.rule == "mean_of_skewed")
    assert "total" in skew.keep_if and "Keep yours if" in skew.render()


def test_default_matcher_refuses_ambiguous_method(session):
    # 'nuique' is one slip from both 'nunique' and 'unique': learnstat must not guess
    r = run(session, "n = df['country'].nuique()")
    assert not r.ok and not any(a.applied for a in r.attempts)


def test_matcher_can_be_swapped_for_ablation_and_restored(session):
    nearest = lambda w, c: max((x for x in c if x != w), key=lambda x: difflib.SequenceMatcher(None, w, x).ratio())
    recovery.set_matcher(nearest)
    try:
        r = run(session, "n = df['country'].nuique()")
        assert any(a.applied for a in r.attempts)  # plain autocorrect guesses
    finally:
        recovery.set_matcher(None)
    r = run(session, "n = df['country'].nuique()")
    assert not any(a.applied for a in r.attempts)


def test_small_sample_nan_is_not_blamed_on_missing_values(session):
    r = run(session, "from scipy import stats\nx = stats.shapiro([1, 2])")
    assert r.ok and r.notes
    assert any("too small" in n for n in r.notes)
    assert not any("missing values" in n for n in r.notes)
