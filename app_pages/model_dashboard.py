"""Forecast model page: pick a model, a station and a test-period date, and see its prediction.

The models in src/forecast_model/ are trained here from data/history/dataset.csv exactly as
src/evaluate_models.py trains them (tuned on validation, refit on train + validation), then
cached. Every date offered is from the test period, which the model never saw.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import sklearn
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from forecast_model.data import CITY, CUTOFFS, START, TEST_START, VAL_START, label, load_dataset, split  # noqa: E402
from forecast_model.evaluation import baselines, climatology, score  # noqa: E402
from forecast_model.features import build_features, target_column, uncertainty_features  # noqa: E402
from forecast_model.markets import MIN_SIGMA, bracket_prob, load_settled_markets, std_ppf  # noqa: E402
from forecast_model.models import candidates, fit_family  # noqa: E402
from forecast_model.uncertainty import fit_sigma, prob_scores  # noqa: E402

HISTORY = ROOT / "data" / "history"
DATASET = HISTORY / "dataset.csv"
COLORS = {"ink": "#191919", "accent": "#257de0", "base": "#c3cad3", "pale": "#cce3fd",
          "up": "#257de0", "down": "#f47230"}
METRICS = {"high": "High", "low": "Low"}
MODELS = {
    "ridge": {
        "index": "01", "name": "Ridge regression", "method": "ML: Ridge regression",
        "description": "A linear blend of the source forecasts, their trailing biases, ensemble "
                       "statistics, persistence and season. Inputs are imputed and standardized, "
                       "cities are one-hot encoded, and the L2 strength is chosen on validation.",
        "inputs": "Impute missing values (with indicators), standardize, one-hot city",
    },
    "boost": {
        "index": "02", "name": "Gradient boosting", "method": "ML: Gradient boosting",
        "description": "Histogram gradient-boosted trees over the same features, so the blend can "
                       "change with season, source spread and city. Learning rate and tree depth "
                       "are chosen on validation.",
        "inputs": "Raw values (trees handle missing values), one-hot city",
    },
}
SIGMAS = {"model3": "Model 3: σ per day", "fixed": "Fixed σ per city"}


def tail_text(nu) -> str:
    return "normal" if nu is None else f"Student-t (ν = {nu:g})"


# ---------------------------------------------------------------------------
# Training and data
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def dataset(mtime: float) -> pd.DataFrame:
    return load_dataset(DATASET)


@st.cache_data(show_spinner=False)
def settled_brackets(metric: str) -> pd.DataFrame:
    return load_settled_markets(HISTORY, metric)


@st.cache_resource(show_spinner=False, max_entries=8)
def trained(family: str, cutoff_name: str, metric: str, mtime: float) -> dict:
    """Train one model family and its Model 3 uncertainty, then score both on the test period."""
    cutoff = CUTOFFS[cutoff_name]
    df, features = build_features(dataset(mtime), metric, cutoff)
    df, sigma_features = uncertainty_features(df, metric, cutoff)
    target = target_column(metric)
    train, val, test = split(df.dropna(subset=[target]))
    columns = features + ["station_id"]
    models = candidates(features)[family]
    fit = fit_family(models, columns, target, train, val, test)
    sigma3 = fit_sigma(models[fit.name], columns, target, sigma_features, train, val, test)

    methods = {MODELS[family]["method"]: fit.test_pred,
               **baselines(test, metric, cutoff, climatology(pd.concat([train, val]), target))}
    table, per_city = score(methods, test[target], test["station_id"])
    fixed = test["station_id"].map(fit.sigma).clip(lower=MIN_SIGMA)
    return {
        "fit": fit, "sigma3": sigma3, "pipeline": models[fit.name], "table": table, "per_city": per_city,
        "calibration": {"fixed": prob_scores(test[target], fit.test_pred, fixed),
                        "model3": prob_scores(test[target], fit.test_pred, sigma3.test_sigma, sigma3.nu)},
        "test": test.assign(mu=fit.test_pred, sigma_fixed=fixed, sigma_model3=sigma3.test_sigma),
        "sizes": {"train": len(train), "val": len(val), "test": len(test)},
    }


def feature_label(name: str, metric: str) -> str:
    """Readable name for a pipeline output column such as 'num__gfs_day2_bias_30d'."""
    name = name.split("__", 1)[-1]
    if name.startswith("station_id_"):
        return "City: " + CITY.get(name.removeprefix("station_id_"), name)
    prefix = ""
    if name.startswith("missingindicator_"):
        name, prefix = name.removeprefix("missingindicator_"), "Missing: "
    fixed = {"ens_mean": "Average of sources", "ens_median": "Median of sources",
             "ens_spread": "Source spread (std)", "ens_range": "Source range",
             "persistence": "Observed 2 days earlier", "doy_sin": "Season (sine)", "doy_cos": "Season (cosine)"}
    if name in fixed:
        return prefix + fixed[name]
    for suffix, text in ((f"_{metric}_f", "forecast"), ("_bias_7d", "7-day bias"),
                         ("_bias_30d", "30-day bias"), ("_debiased", "bias-corrected")):
        if name.endswith(suffix):
            return f"{prefix}{label(name.removesuffix(suffix))} {text}"
    return prefix + name


# ---------------------------------------------------------------------------
# Brackets
# ---------------------------------------------------------------------------

def bracket_name(kind: str, floor: float, cap: float) -> str:
    if kind == "less":
        return f"≤ {cap - 1:.0f}°"
    if kind == "greater":
        return f"≥ {floor + 1:.0f}°"
    return f"{floor:.0f}–{cap:.0f}°"


def bracket_table(station: str, day: str, metric: str, mu: float, sigma: float, nu, observed: float):
    """Bracket probabilities for one station-day: the settled Kalshi event when one exists,
    otherwise illustrative 2 °F brackets around the prediction."""
    markets = settled_brackets(metric)
    event = markets[(markets["station_id"] == station) & (markets["date"] == day)] if not markets.empty else markets
    if not event.empty:
        rows = [(r.strike_type, r.floor_strike, r.cap_strike, bool(r.won)) for r in event.itertuples()]
        real = True
    else:
        start = int(round(mu)) - 6
        rows = [("less", np.nan, start, observed <= start - 1)]
        rows += [("between", start + 2 * k, start + 2 * k + 1, start + 2 * k <= observed <= start + 2 * k + 1)
                 for k in range(6)]
        rows += [("greater", start + 11, np.nan, observed >= start + 12)]
        real = False
    order = {"less": -np.inf, "greater": np.inf}
    rows.sort(key=lambda r: order.get(r[0], r[1]))
    out = pd.DataFrame([{
        "Bracket": bracket_name(kind, floor, cap) + ("  ✓" if won else ""),
        "Probability": bracket_prob(kind, floor, cap, mu, max(sigma, MIN_SIGMA), nu), "Settled": won,
    } for kind, floor, cap, won in rows])
    out["top"] = out["Probability"] == out["Probability"].max()
    return out, real


def bracket_chart(df: pd.DataFrame) -> alt.Chart:
    base = alt.Chart(df).encode(
        y=alt.Y("Bracket:N", sort=df["Bracket"].tolist(), title=None),
        x=alt.X("Probability:Q", axis=alt.Axis(format="%"), title=None,
                scale=alt.Scale(domain=[0, max(0.05, float(df["Probability"].max()) * 1.2)], nice=False)),
        tooltip=["Bracket", alt.Tooltip("Probability:Q", format=".1%"), "Settled"],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
        color=alt.condition(alt.datum["top"], alt.value(COLORS["accent"]), alt.value(COLORS["pale"])))
    text = base.mark_text(align="left", dx=6, color=COLORS["ink"]).encode(
        text=alt.Text("Probability:Q", format=".1%"))
    return (bars + text).properties(height=34 * len(df) + 20)


def method_chart(table: pd.DataFrame, highlight: str) -> alt.Chart:
    df = table.assign(ours=table["method"] == highlight)
    base = alt.Chart(df).encode(
        y=alt.Y("method:N", sort=df.sort_values("mae")["method"].tolist(), title=None,
                axis=alt.Axis(labelLimit=240)),
        x=alt.X("mae:Q", title="Mean absolute error (°F) · lower is better",
                scale=alt.Scale(domain=[0, float(df["mae"].max()) * 1.15], nice=False)),
        tooltip=[alt.Tooltip("method:N", title="Method"), alt.Tooltip("mae:Q", title="MAE", format=".2f"),
                 alt.Tooltip("bias:Q", title="Bias", format="+.2f"),
                 alt.Tooltip("within_1f:Q", title="Within 1°F", format=".0%"), alt.Tooltip("n:Q", title="Cases")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.6}).encode(
        color=alt.condition(alt.datum["ours"], alt.value(COLORS["accent"]), alt.value(COLORS["base"])))
    text = base.mark_text(align="left", dx=6, color=COLORS["ink"]).encode(text=alt.Text("mae:Q", format=".2f"))
    return (bars + text).properties(height=30 * len(df) + 30)


def simple_bars(df: pd.DataFrame, y: str, x: str, title: str, fmt: str = ".2f", signed: bool = False) -> alt.Chart:
    base = alt.Chart(df).encode(y=alt.Y(f"{y}:N", sort=df[y].tolist(), title=None, axis=alt.Axis(labelLimit=240)),
                                tooltip=[y, alt.Tooltip(f"{x}:Q", format=fmt)])
    color = (alt.condition(alt.datum[x] > 0, alt.value(COLORS["up"]), alt.value(COLORS["down"])) if signed
             else alt.value(COLORS["accent"]))
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.6}).encode(x=alt.X(f"{x}:Q", title=title), color=color)
    if signed:
        return bars.properties(height=26 * len(df) + 30)
    text = base.mark_text(align="left", dx=6, color=COLORS["ink"]).encode(x=f"{x}:Q", text=alt.Text(f"{x}:Q", format=fmt))
    return (bars + text).properties(height=30 * len(df) + 30)


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Model registry")
    family = st.radio("Model", list(MODELS), label_visibility="collapsed",
                      format_func=lambda f: f"{MODELS[f]['index']} · {MODELS[f]['name']}")
    sigma_kind = st.radio("Uncertainty", list(SIGMAS), format_func=SIGMAS.get,
                          help="How wide the forecast distribution is. Model 3 learns a σ for every day "
                               "from source disagreement, forecast revisions, recent error and season.")
    cutoff_name = st.radio("Prediction cutoff", list(CUTOFFS), format_func=lambda c: CUTOFFS[c].description,
                           help="Only forecasts published by this moment are used. The 11 AM cutoff is "
                                "the main result because it matches when Kalshi markets are open.")
    metric = st.segmented_control("Temperature", list(METRICS), format_func=METRICS.get,
                                  default="high", key="model_metric") or "high"
    st.caption(f"Candidates are compared on validation dates from {VAL_START} until {TEST_START}. The "
               f"winner is refit on every date from {START} until {TEST_START} and scored once on test "
               f"dates from {TEST_START} on.")

if not DATASET.exists():
    st.error("data/history/dataset.csv is missing. Run `python src/backfill_history.py` and "
             "`python src/build_dataset.py`, or pull the latest commits.")
    st.stop()

info, cutoff = MODELS[family], CUTOFFS[cutoff_name]
with st.spinner(f"Training {info['name'].lower()} and Model 3 (first load only)…"):
    model = trained(family, cutoff_name, metric, DATASET.stat().st_mtime)
fit, sigma3, test = model["fit"], model["sigma3"], model["test"]
table = model["table"]
ours = table.set_index("method").loc[info["method"]]
target = target_column(metric)

# --- Header ----------------------------------------------------------------
st.caption(f"MODEL {info['index']} · SCIKIT-LEARN {sklearn.__version__} · {METRICS[metric].upper()} TEMPERATURE")
st.title(info["name"])
st.write(info["description"])
tags = [f":blue-badge[{ours['mae']:.2f} °F test MAE]", f":gray-badge[Chosen: {fit.name}]",
        f":gray-badge[σ: {sigma3.name + ', ' + tail_text(sigma3.nu) if sigma_kind == 'model3' else 'fixed per city'}]",
        f":gray-badge[{model['sizes']['train'] + model['sizes']['val']:,} training station-days]"]
st.markdown(" ".join(tags))

left, right = st.columns([2, 3], gap="large")

# --- Input -------------------------------------------------------------------
with left:
    st.subheader("Input")
    stations = sorted(test["station_id"].unique(), key=lambda s: CITY.get(s, s))
    station = st.selectbox("Station", stations, format_func=lambda s: CITY.get(s, s))
    days = test.loc[test["station_id"] == station, "date"]
    first, last = date.fromisoformat(days.min()), date.fromisoformat(days.max())
    picked = st.date_input("Target date (test period)", value=last, min_value=first, max_value=last,
                           format="YYYY-MM-DD")
    match = test[(test["station_id"] == station) & (test["date"] == picked.isoformat())]
    row = match.iloc[0] if not match.empty else None

    if row is not None:
        st.markdown("**Source forecasts at the cutoff**")
        inputs = pd.DataFrame([{
            "Source": label(s), "Forecast (°F)": row[f"{s}_{metric}_f"],
            "30-day bias (°F)": row[f"{s}_bias_30d"], "Bias-corrected (°F)": row[f"{s}_debiased"],
        } for s in cutoff.sources])
        st.dataframe(inputs, hide_index=True, width="stretch", column_config={
            "Forecast (°F)": st.column_config.NumberColumn(format="%.0f"),
            "30-day bias (°F)": st.column_config.NumberColumn(format="%+.1f"),
            "Bias-corrected (°F)": st.column_config.NumberColumn(format="%.1f"),
        })
        st.caption(f"Average {row['ens_mean']:.1f} °F · spread {row['ens_spread']:.1f} °F · "
                   f"observed 2 days earlier {row['persistence']:.0f} °F")

    st.markdown("**Feature pipeline**")
    sigma_step = (f"Model 3 σ: `{sigma3.name}`, {tail_text(sigma3.nu)} tail" if sigma_kind == "model3"
                  else "Fixed σ per city: validation residual spread")
    st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate([
        f"{len(cutoff.sources)} source forecasts: {', '.join(label(s) for s in cutoff.sources)}",
        "Ensemble mean, median, spread and range",
        "Trailing 7- and 30-day bias per source (observations lag 2 days)",
        "Bias-corrected forecast per source",
        "Persistence and season (day of year)",
        info["inputs"],
        f"`{fit.name}` predicts the temperature",
        sigma_step,
    ], start=1)))

# --- Prediction ----------------------------------------------------------------
with right, st.container(border=True):
    st.subheader("Prediction")
    if row is None:
        st.info("No verified observation for this station and date, so it isn't in the test set. "
                "Pick another date.")
    else:
        mu, observed = float(row["mu"]), float(row[target])
        sigma = float(row[f"sigma_{sigma_kind}"])
        nu = sigma3.nu if sigma_kind == "model3" else None
        half = float(std_ppf(0.9, nu)) * sigma
        inside = abs(observed - mu) <= half

        p1, p2, p3 = st.columns(3)
        p1.metric(f"Predicted {metric}", f"{mu:.1f} °F", delta=f"{mu - observed:+.1f} °F vs observed",
                  delta_color="off")
        p2.metric("Observed", f"{observed:.0f} °F")
        p3.metric("Uncertainty σ", f"± {sigma:.1f} °F")
        badge = ":green-badge[Inside 80% range]" if inside else ":orange-badge[Outside 80% range]"
        st.markdown(f"{badge} 80% range {mu - half:.1f} to {mu + half:.1f} °F")

        brackets, real = bracket_table(station, row["date"], metric, mu, sigma, nu, observed)
        st.markdown("**Bracket probabilities**")
        st.altair_chart(bracket_chart(brackets), width="stretch")
        st.caption(("Settled Kalshi brackets for this event" if real else
                    "Illustrative 2 °F brackets (no settled Kalshi event on file for this date)")
                   + f". ✓ marks the bracket that settled. {tail_text(nu)[0].upper() + tail_text(nu)[1:]} distribution "
                     f"around the prediction, σ floored at {MIN_SIGMA} °F.")

# --- Evaluation ------------------------------------------------------------------
st.divider()
st.header("Model evaluation")
st.caption(f"Test period from {TEST_START}: every method scored on the same {int(ours['n']):,} station-days. "
           f"Cutoff: {cutoff.description}.")
rank = int(table.index[table["method"] == info["method"]][0]) + 1
k1, k2, k3, k4 = st.columns(4)
k1.metric("Test MAE", f"{ours['mae']:.2f} °F", help="Average size of the miss, ignoring direction.")
k2.metric("Within 1 °F", f"{ours['within_1f']:.0%}", help="After rounding to whole degrees, as Kalshi settles.")
k3.metric("Bias", f"{ours['bias']:+.2f} °F", help="Positive means too warm.")
k4.metric("Rank", f"{rank} of {len(table)}", help="Among the model, single sources and simple baselines.")

e1, e2 = st.columns([3, 2], gap="large")
with e1:
    st.subheader("Against sources and baselines")
    st.altair_chart(method_chart(table, info["method"]), width="stretch")
with e2:
    st.subheader("Error by city")
    cities = model["per_city"][info["method"]].sort_values().rename("MAE (°F)").rename_axis("City").reset_index()
    st.altair_chart(simple_bars(cities, "City", "MAE (°F)", "Mean absolute error (°F)"), width="stretch")

st.subheader("Is the uncertainty right?")
calibration = pd.DataFrame([{
    "σ": SIGMAS[kind], "Log score": s["log_score"], "Mean σ (°F)": s["mean_sigma"],
    "In 50% range": s["coverage_50"], "In 80% range": s["coverage_80"], "In 90% range": s["coverage_90"],
} for kind, s in model["calibration"].items()])
st.dataframe(calibration, hide_index=True, width="stretch", column_config={
    "Log score": st.column_config.NumberColumn(format="%.3f", help="Lower is better."),
    "Mean σ (°F)": st.column_config.NumberColumn(format="%.2f"),
    **{c: st.column_config.NumberColumn(format="percent") for c in ("In 50% range", "In 80% range", "In 90% range")},
})
st.caption("A calibrated forecast lands the observation in its 50/80/90% ranges 50/80/90% of the time. "
           "The log score rates the probability given to the whole degree that settled.")

with st.expander("How the model was chosen"):
    t1, t2 = st.columns([2, 3], gap="large")
    with t1:
        st.markdown("**Candidates on validation**")
        tuning = pd.DataFrame({"Candidate": list(fit.val_mae), "Validation MAE (°F)": list(fit.val_mae.values())})
        tuning["Chosen"] = tuning["Candidate"] == fit.name
        st.dataframe(tuning.sort_values("Validation MAE (°F)"), hide_index=True, width="stretch",
                     column_config={"Validation MAE (°F)": st.column_config.NumberColumn(format="%.3f")})
    with t2:
        if family == "ridge":
            pipe = model["pipeline"]
            weights = pd.DataFrame({"Feature": [feature_label(n, metric) for n in pipe[0].get_feature_names_out()],
                                    "Weight": pipe[-1].coef_})
            weights = weights.reindex(weights["Weight"].abs().sort_values(ascending=False).index).head(12)
            st.markdown("**Largest weights** (°F per standard deviation)")
            st.altair_chart(simple_bars(weights, "Feature", "Weight", "Weight · blue raises, orange lowers",
                                        fmt="+.2f", signed=True), width="stretch")
        else:
            st.markdown("**Settings**")
            st.markdown("Up to 400 boosting rounds, L2 regularization 1.0. Trees have no single weight per "
                        "feature, so compare the candidates instead.")

st.caption("Model and dataset: src/forecast_model/ and data/history/dataset.csv. "
           "See docs/model-evaluation.md for the full evaluation, including Kalshi price comparisons.")
