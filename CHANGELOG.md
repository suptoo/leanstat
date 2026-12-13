# Changelog

All notable changes to learnstat are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased] - 0.2.4

### Added
- Paper benchmarks for *Fix the slip, explain the method* (NTTS 2027) in `benchmarks/`: the trainee script of
  Figure 2 and the generated-slip benchmark with the matching-rule ablation of Table 1.
- `learnstat.recovery.set_matcher()`, a hook that swaps the name-matching rule for ablation studies.
- Every advisor note now has a **Keep yours if** line saying when the original choice is right.
- `tests/test_paper_claims.py`, which guards the behaviour the paper describes (alternatives, `/describe`,
  `/reject` with a reason, unchanged source files, Figure 2, and zero wrong repairs on the confirmation set).
- Continuous integration: lint (ruff), type check (mypy), tests on Python 3.10 to 3.13 and on Windows and macOS,
  the paper benchmark, and a build check with `twine check`.
- `py.typed`, so type checkers use learnstat's annotations.
- `CITATION.cff`, `CONTRIBUTING.md` and this changelog.
- `learnstat --version` and `python -m learnstat`.
- Tests for the command-line tool (`tests/test_cli.py`) and more slash-command tests; coverage is now 75%.

### Fixed
- A misspelled column after `groupby` (for example `df.groupby("group")["Score"]`) is now repaired. pandas
  reports it as `Column not found: Score`, which learnstat used to read as the column name.
- A NaN from a sample that is too small is no longer blamed on missing values.
- Project URLs point to the actual repository, github.com/suptoo/leanstat.

### Changed
- Packaging metadata: SPDX licence expression, classifiers, keywords, and a single source for the version
  (`learnstat.__version__`).
- The PyPI publish workflow runs the tests and `twine check` before uploading.
- The guided AI setup module is now `learnstat.wizard` (was `learnstat.setup`, a name easily confused with a
  packaging `setup.py`). It is internal; the `learnstat setup` command is unchanged.

## [0.2.3] - 2026-10-15

First releases on PyPI (0.1.0 to 0.2.3, all published on 2026-10-15): dataset profiling and Markdown memory,
data-aware advisor, guarded error recovery, slash commands, Jupyter extension, command-line tool, guided AI setup
and home menu.

[Unreleased]: https://github.com/suptoo/leanstat/compare/main...HEAD
[0.2.3]: https://pypi.org/project/learnstat/0.2.3/
