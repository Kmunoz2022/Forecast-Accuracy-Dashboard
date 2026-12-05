"""Model 4: does weather add information beyond Kalshi's price at the same moment?

Each bracket's probability is a logistic (softmax) model over the brackets of its day:

    p_i ∝ exp(w_market * log market_p_i + w_weather * log model_p_i)

w_market = 1, w_weather = 0 is the market itself. Fitting only w_market recalibrates the
market (sharper or flatter), so comparing against that variant credits weather only for
information the market lacks, not for fixing the market's confidence.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp

from forecast_model.contribution import paired_bootstrap
from forecast_model.data import CITY
from forecast_model.markets import scores

FLOOR = 1e-4  # probabilities are clipped before taking logs


def _inputs(m: pd.DataFrame, columns: list[str]) -> np.ndarray:
    return np.log(np.clip(m[columns].to_numpy(dtype=float), FLOOR, 1))


def pool_probs(m: pd.DataFrame, columns: list[str], weights) -> pd.Series:
    """Bracket probabilities from the weighted log inputs, normalized within each event."""
    score = pd.Series(_inputs(m, columns) @ np.asarray(weights, dtype=float), m.index)
    return np.exp(score - score.groupby(m["event_ticker"]).transform(logsumexp))


def fit_pool(m: pd.DataFrame, columns: list[str]) -> np.ndarray:
    """Weights that maximize the probability given to each event's winning bracket."""
    X = _inputs(m, columns)
    events = pd.factorize(m["event_ticker"])[0]
    won = m["won"].to_numpy() == 1

    def loss(w):
        s = X @ w
        lse = np.full(events.max() + 1, -np.inf)
        np.logaddexp.at(lse, events, s)
        return float(np.mean(lse[events[won]] - s[won]))

    start = np.ones(len(columns)) / len(columns)
    return minimize(loss, start, method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-7}).x


def event_log_loss(m: pd.DataFrame, column: str) -> pd.Series:
    """−log probability of each event's winning bracket, indexed by event."""
    winners = m[m["won"] == 1]
    return pd.Series(-np.log(np.clip(winners[column].to_numpy(), FLOOR, 1)), winners["event_ticker"].to_numpy())


def market_model_test(m: pd.DataFrame, weather_column: str, sigma_column: str, holdout_start: str) -> dict:
    """Fit on events before `holdout_start`, score after it, on the same events for every variant.
    Robustness: weights refit month by month, and holdout results by city and by how uncertain
    the weather model was that day (Model 3's sigma, in thirds)."""
    tune, hold = m[m["date"] < holdout_start], m[m["date"] >= holdout_start].copy()
    variants = {"market_recalibrated": ["market_p"], "market_weather": ["market_p", weather_column],
                "weather_only": [weather_column]}
    weights = {name: fit_pool(tune, cols) for name, cols in variants.items()}
    for name, cols in variants.items():
        hold[f"{name}_p"] = pool_probs(hold, cols, weights[name])

    names = ["market"] + list(variants)
    losses = {n: event_log_loss(hold, "market_p" if n == "market" else f"{n}_p") for n in names}
    dates = hold.drop_duplicates("event_ticker").set_index("event_ticker")["date"].reindex(losses["market"].index)

    def compare(a, b):  # positive improvement = a has lower log loss than b
        return {"a": a, "b": b, **paired_bootstrap(losses[a], losses[b], pd.Series(dates.to_numpy(), losses[a].index))}

    return {"holdout_start": holdout_start, "tune_events": int(tune["event_ticker"].nunique()),
            "holdout_events": int(hold["event_ticker"].nunique()),
            "weights": {n: dict(zip(variants[n], np.round(w, 3).tolist())) for n, w in weights.items()},
            "scores": {n: scores(hold, "market_p" if n == "market" else f"{n}_p") for n in names},
            "significance": [compare("market_weather", "market_recalibrated"),
                             compare("market_weather", "market"),
                             compare("market_recalibrated", "market")],
            "by_month": weights_by_month(m, weather_column),
            "by_city": holdout_slices(hold, hold["station_id"].map(CITY)),
            "by_uncertainty": holdout_slices(hold, pd.qcut(hold[sigma_column], 3,
                                                           labels=["low σ", "middle σ", "high σ"]))}


def weights_by_month(m: pd.DataFrame, weather_column: str) -> list[dict]:
    """Recalibration and market + weather weights fitted separately in each month. A market
    weight above 1 every month means the underconfidence is not one season's quirk."""
    rows = []
    for month, frame in m.groupby(m["date"].str[:7]):
        recal = fit_pool(frame, ["market_p"])
        both = fit_pool(frame, ["market_p", weather_column])
        rows.append({"month": month, "events": int(frame["event_ticker"].nunique()),
                     "market_weight_alone": float(recal[0]), "market_weight": float(both[0]),
                     "weather_weight": float(both[1])})
    return rows


def holdout_slices(hold: pd.DataFrame, slice_of: pd.Series) -> list[dict]:
    """Market + weather against the recalibrated market within each slice of holdout days."""
    rows = []
    for name, frame in hold.groupby(slice_of, observed=True):
        losses = {n: event_log_loss(frame, f"{n}_p") for n in ("market", "market_recalibrated", "market_weather")}
        dates = frame.drop_duplicates("event_ticker").set_index("event_ticker")["date"]
        dates = pd.Series(dates.reindex(losses["market"].index).to_numpy(), losses["market"].index)
        rows.append({"slice": str(name), **{f"log_loss_{n}": float(v.mean()) for n, v in losses.items()},
                     "weather_vs_recalibrated": paired_bootstrap(losses["market_weather"],
                                                                 losses["market_recalibrated"], dates)})
    return rows
