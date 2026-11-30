"""What machine learning adds: feature ablation and paired significance tests on test errors."""
from __future__ import annotations

import numpy as np
import pandas as pd

from forecast_model.data import Cutoff
from forecast_model.models import candidates, fit_family

BLOCK_DAYS = 7         # resample whole weeks: errors on nearby days and across cities are correlated
BOOTSTRAP_DRAWS = 10_000


def feature_groups(features: list[str], cutoff: Cutoff, metric: str) -> dict[str, list[str]]:
    """Every engineered feature in exactly one group. City is always kept."""
    raw = [f"{s}_{metric}_f" for s in cutoff.sources]
    groups = {
        "Raw forecasts": raw,
        "Ensemble stats (mean, median, spread, range)": ["ens_mean", "ens_median", "ens_spread", "ens_range"],
        # Trailing bias and bias-corrected forecasts carry the same information; dropping
        # either alone leaves it recoverable from the other, so they go together.
        "Recent bias (trailing bias + corrected forecasts)":
            [f for f in features if f.endswith(("_bias_7d", "_bias_30d", "_debiased"))],
        "Persistence (temperature 2 days earlier)": ["persistence"],
        "Season (day of year)": ["doy_sin", "doy_cos"],
    }
    grouped = [f for group in groups.values() for f in group]
    assert sorted(grouped) == sorted(features), "every feature must be in exactly one group"
    return groups


def ablation(features: list[str], groups: dict[str, list[str]], target: str, train: pd.DataFrame,
             val: pd.DataFrame, test: pd.DataFrame, keep: pd.Series) -> pd.DataFrame:
    """Ridge retuned and refit without each group in turn, scored on the `keep` test rows.
    A large increase in error means the group carried information the others did not."""
    def test_mae(subset: list[str]) -> float:
        columns = subset + ["station_id"]
        fit = fit_family(candidates(subset)["ridge"], columns, target, train, val, test)
        return float(np.mean(np.abs(fit.test_pred[keep] - test.loc[keep, target])))

    full = test_mae(features)
    rows = [{"removed": "Nothing (full model)", "mae": full, "change": 0.0}]
    for name, group in groups.items():
        mae = test_mae([f for f in features if f not in group])
        rows.append({"removed": name, "mae": mae, "change": mae - full})
    return pd.DataFrame(rows)


def paired_bootstrap(error_a: pd.Series, error_b: pd.Series, dates: pd.Series,
                     draws: int = BOOTSTRAP_DRAWS, seed: int = 0) -> dict:
    """How much lower method A's absolute error is than B's, with a 95% interval from
    resampling whole weeks of station-days. Both methods are scored on the same rows,
    so day-to-day difficulty cancels in the difference."""
    diff = error_b.abs() - error_a.abs()  # positive when A is better
    week = (pd.to_datetime(dates) - pd.Timestamp("2000-01-03")).dt.days // BLOCK_DAYS
    blocks = diff.groupby(week.to_numpy()).agg(["sum", "count"])
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(blocks), size=(draws, len(blocks)))
    means = blocks["sum"].to_numpy()[pick].sum(axis=1) / blocks["count"].to_numpy()[pick].sum(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    # Two-sided: how often resampling puts the difference on the other side of zero.
    p_value = min(1.0, 2 * min(np.mean(means <= 0), np.mean(means >= 0)))
    return {"improvement": float(diff.mean()), "ci_low": float(low), "ci_high": float(high),
            "p_value": float(p_value), "a_better_days": float(np.mean(diff > 0)),
            "weeks": int(len(blocks)), "n": int(len(diff))}
