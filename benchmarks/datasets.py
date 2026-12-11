"""The three synthetic datasets used in the paper's generated-slip benchmark.

* ``survey``     examples/survey.csv (400 respondents, made by examples/make_survey.py)
* ``lfs``        a synthetic extract with EU-LFS-style variable codes (HWUSUAL, HWACTUAL, ...)
* ``indicator``  a wide indicator table with one column per year, y2015 to y2024

All are synthetic; no microdata are used. Each dataset is returned together with
the numeric and the categorical column that the method and keyword templates use.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def survey() -> pd.DataFrame:
    return pd.read_csv(ROOT / "examples" / "survey.csv")


def lfs(n: int = 600, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    hwusual = np.clip(rng.normal(37, 9, n).round(), 1, 80)
    df = pd.DataFrame({
        "COUNTRY": rng.choice(["BE", "BG", "DE", "FR", "IT", "PL", "RO", "SE"], n),
        "YEAR": rng.choice([2022, 2023, 2024], n),
        "QUARTER": rng.integers(1, 5, n),
        "SEX": rng.choice([1, 2], n),
        "AGE": rng.integers(15, 75, n),
        "ILOSTAT": rng.choice([1, 2, 3], n, p=[0.7, 0.05, 0.25]),
        "HWUSUAL": hwusual,
        "HWACTUAL": np.clip(hwusual + rng.normal(0, 4, n).round(), 0, 90),
        "NACE1D": rng.choice(list("ABCFGHIJKMNOPQ"), n),
        "ISCO1D": rng.integers(0, 10, n),
        "DEGURBA": rng.choice([1, 2, 3], n),
        "HATLEVEL": rng.choice(["L", "M", "H"], n),
        "FTPT": rng.choice([1, 2], n, p=[0.8, 0.2]),
        "COEFF": rng.gamma(2.0, 150.0, n).round(1),
    })
    df.loc[rng.choice(n, 40, replace=False), "HWACTUAL"] = np.nan
    return df


def indicator(seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    geos = ["BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT", "CY",
            "LV", "LT", "LU", "HU", "MT", "NL", "AT", "PL", "PT", "RO", "SI", "SK", "FI", "SE"]
    rows = []
    for ind, unit, base in [("unemployment_rate", "PC_ACT", 7.0), ("employment_rate", "PC_POP", 70.0),
                            ("gdp_per_capita", "EUR_HAB", 30000.0)]:
        for g in geos:
            level = base * rng.lognormal(0, 0.25)
            trend = rng.normal(0, 0.02)
            rows.append([g, ind, unit] + [round(level * (1 + trend) ** t * rng.lognormal(0, 0.03), 2) for t in range(10)])
    df = pd.DataFrame(rows, columns=["geo", "indicator", "unit"] + [f"y{y}" for y in range(2015, 2025)])
    df.loc[rng.choice(len(df), 6, replace=False), "y2015"] = np.nan
    return df


DATASETS = {
    # name: (loader, numeric column, categorical column)
    "survey": (survey, "hours_online", "country"),
    "lfs": (lfs, "HWUSUAL", "NACE1D"),
    "indicator": (indicator, "y2024", "indicator"),
}
