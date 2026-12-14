"""Historical model evaluation, matched opening-price comparisons and a past-day lookup."""

from __future__ import annotations

from datetime import date, datetime
from math import ceil
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from app_pages import _atmosphere as atm
from app_pages._accuracy_charts import quality_legend, ranking_bars
from app_pages._brackets import bracket_name
from app_pages._model_training import (
    DATASET, HISTORY, MODELS, hit_rates, market_file_times, settled_brackets, trained,
)
from forecast_model.data import CITY, CUTOFFS
from forecast_model.features import target_column
from forecast_model.markets import add_model_probs, std_ppf


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------


def _day_brackets(metric: str, station_id: str, day: str, mu: float, sigma: float, nu: float | None) -> list[dict]:
    """The model's chance for each Kalshi bracket that day, coldest first ([] if no event)."""
    markets = settled_brackets(metric, market_file_times(HISTORY / "kalshi"))
    if markets.empty:
        return []
    event = markets[(markets["station_id"] == station_id) & (markets["date"] == day)]
    if event.empty:
        return []
    event = add_model_probs(event, "model_p", [mu] * len(event), [sigma] * len(event), nu=nu)
    edge = {"less": float("-inf"), "greater": float("inf")}
    rows = sorted(event.itertuples(), key=lambda r: edge.get(r.strike_type, r.floor_strike))
    return [
        {
            "name": bracket_name(r.strike_type, r.floor_strike, r.cap_strike),
            "p": float(r.model_p),
            "won": bool(r.won),
        }
        for r in rows
    ]


def _range_chart_html(lower: float, upper: float, mu: float, actual: float) -> str:
    low, high = min(lower, actual), max(upper, actual)
    pad = max(1.0, (high - low) * 0.12)
    start, span = low - pad, (high - low) + 2 * pad

    def pos(value: float) -> float:
        return (value - start) / span * 100

    return (
        f'<div class="range-chart" role="img" aria-label="80% range {lower:.1f} to {upper:.1f} degrees, '
        f'predicted {mu:.1f}, actual {actual:.0f}">'
        '<div class="range-axis"></div>'
        f'<div class="range-band" style="left:{pos(lower):.2f}%;width:{pos(upper) - pos(lower):.2f}%"></div>'
        f'<i class="range-dot" style="left:{pos(mu):.2f}%"></i>'
        f'<i class="range-dot actual" style="left:{pos(actual):.2f}%"></i>'
        f'<span class="range-end" style="left:{pos(lower):.2f}%">{lower:.1f}°</span>'
        f'<span class="range-end" style="left:{pos(upper):.2f}%">{upper:.1f}°</span>'
        "</div>"
        '<div class="range-key" aria-hidden="true">'
        '<span><i class="range-dot"></i>Predicted</span>'
        '<span><i class="range-dot actual"></i>Actual</span>'
        '<span><i class="range-band"></i>80% range</span>'
        "</div>"
    )


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------


atm.init_atmosphere_state()

if not DATASET.exists():
    st.html(
        """
<header class="page-title deck-width enter">
  <p class="eyebrow">03 / Historical model evaluation</p>
  <h1>Model vs Market</h1>
</header>
"""
    )
    st.warning(
        "Historical dataset is not available in this deployment. Model vs market comparisons will appear once data/history/dataset.csv is published."
    )
    st.stop()


# --- Title + model selector --------------------------------------------------

st.html(
    """
<header class="page-title deck-width enter">
  <p class="eyebrow">03 / Historical model evaluation</p>
  <h1>Can a model beat the market?</h1>
  <p class="subhead">Compare midnight temperature forecasts and see who picked the winning bracket one hour after the market opened.</p>
</header>
"""
)

model_family = st.selectbox(
    "Model to inspect",
    options=list(MODELS.keys()),
    format_func=lambda k: MODELS[k],
    key="mvm_family",
)

metric = st.radio("Temperature", ["high", "low"], format_func=lambda m: f"Daily {m}s",
                  horizontal=True, key="mvm_metric")
with st.spinner(f"Training {MODELS[model_family]} on the historical dataset…"):
    dataset_mtime = DATASET.stat().st_mtime
    model = trained(model_family, "midnight", metric, dataset_mtime)


# Compare methods in degrees, using the same error scale as provider rankings.
error_table = model["table"].dropna(subset=["mae"]).sort_values(["mae", "method"])
if error_table.empty:
    error_chart = f"<figcaption>No shared test cases for daily {metric}s.</figcaption>"
else:
    error_rows = list(error_table[["method", "mae"]].itertuples(index=False, name=None))
    error_chart = (
        f'<figcaption>Mean absolute error across {error_table["n"].iloc[0]:,} shared station-days '
        f'for daily {metric}s at the midnight cutoff. Shorter bars are better.</figcaption>'
        + ranking_bars(error_rows, "miss", max(1, ceil(error_table["mae"].max())))
        + quality_legend("miss")
    )
st.html(
    f"""
<figure class="deck-card report-glass enter" style="margin-top:24px">
  <h2>How far off was each forecast?</h2>
  {error_chart}
</figure>
"""
)


# --- Hit-rate bars (model vs Kalshi) -----------------------------------------

cutoff = CUTOFFS["open"]
hit = hit_rates(model_family, cutoff.name, dataset_mtime, market_file_times(HISTORY / cutoff.prices_dir),
                market_file_times(HISTORY / "kalshi"), metric=metric)
if hit is not None:
    hit_rows = [
        ("Kalshi", hit["kalshi"]["top_bracket_hit_rate"]),
        (MODELS[model_family], hit["model"]["top_bracket_hit_rate"]),
    ]
    st.html(
        f"""
<figure class="deck-card report-glass enter" style="--delay:160ms;margin-top:24px">
  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px">
    <h2 style="font-size:28px">Who picked the winning bracket?</h2>
  </div>
  <figcaption style="margin:4px 0 16px;font-size:14px;color:var(--muted)">
    Daily {metric}s at the 11 AM ET cutoff on the day before measurement. Each of the {hit['events']:,} events has a priced winning bracket. Higher is better.
  </figcaption>
  {ranking_bars(hit_rows, "rate", 1)}
  {quality_legend("rate")}
</figure>
"""
    )
else:
    st.html(
        f"""
<section class="deck-card report-glass enter" style="--delay:160ms;margin-top:24px">
  <h2 style="font-size:28px">Who picked the winning bracket?</h2>
  <p style="color:var(--muted);margin-top:8px;font-size:14px">
    No settled events with a priced winning bracket overlap the opening-cutoff predictions for daily {metric}s.
  </p>
</section>
"""
    )


# --- Sharpened Kalshi (Model 4) ----------------------------------------------

# Model 4 holdout results from src/evaluate_models.py (outputs/ is not deployed):
# daily highs, Jun–Dec 2026, 11 AM cutoff.
log_loss_stats = [
    ("Kalshi", "1.239", "≈29% on the winner"),
    ("Sharpened Kalshi", "1.229", "Kalshi's prices, made slightly more confident"),
    ("Our weather model", "1.433", "≈24% on the winner"),
]
log_loss_html = "".join(
    f'<div><dt>{name}</dt><dd class="display">{atm.render_readout(value)}</dd><p>{note}</p></div>'
    for name, value, note in log_loss_stats
)
st.html(
    f"""
<section class="deck-card report-glass enter" style="--delay:200ms;margin-top:24px">
  <h2 style="font-size:28px">Who put the most chance on the winner?</h2>
  <p style="margin-top:8px;font-size:14px;color:var(--muted)">
    Log loss scores the chance each forecast gave the bracket that actually won. Lower is better, and a confident wrong pick costs the most.
    Daily highs, Jun–Dec 2026, 11 AM cutoff.
  </p>
  <dl class="score-line day-stats">{log_loss_html}</dl>
  <p style="margin-top:14px;font-size:14px;color:var(--muted)">
    At midnight: 1.102, 1.095 and 1.286. Sharpening helps a little: clearly at midnight (p = 0.04), not yet proven at 11 AM (p = 0.12).
  </p>
</section>
"""
)


# --- Calibration callout -----------------------------------------------------

coverage = model["coverage_80"]
st.caption(f"The model’s 80% prediction interval contained {coverage:.1%} of observed daily {metric}s in the test period.")


# --- Today's live call -------------------------------------------------------

# Saved each evening by src/predict_live.py: daily highs at the midnight cutoff, never overwritten.
LIVE = Path("data/live")
live_station = atm.station_by_id(atm.load_stations(), st.session_state["atm_station"])
live_tz = ZoneInfo(live_station.timezone)
live_today = datetime.now(live_tz).date().isoformat()
live = pd.read_csv(LIVE / "predictions.csv") if (LIVE / "predictions.csv").exists() else pd.DataFrame()
if not live.empty:
    live = live[(live.station_id == live_station.id) & (live.date == live_today) & (live.cutoff == "midnight")]
if not live.empty:
    call = live.iloc[0]
    brackets = pd.read_csv(LIVE / "brackets.csv")
    brackets = brackets[(brackets.station_id == live_station.id) & (brackets.date == live_today)
                        & (brackets.cutoff == "midnight")]
    actual = "Pending" if pd.isna(call.actual_high) else f"{call.actual_high:.0f}°"
    call_stats = [
        ("Predicted high", f"{call.mu:.1f}°", f"80% range {call.low_80:.0f}–{call.high_80:.0f}°F"),
        ("Actual high", actual, "Kalshi settles the morning after" if actual == "Pending" else "Kalshi settled value"),
    ]
    if not brackets.empty:
        top = brackets.loc[brackets.model_p.idxmax()]
        call_stats.insert(1, ("Our top bracket", top.bracket, f"{top.model_p:.0%} chance"))
    call_html = "".join(
        f'<div><dt>{name}</dt><dd class="display">{atm.render_readout(value)}</dd><p>{note}</p></div>'
        for name, value, note in call_stats
    )
    made_at = datetime.fromisoformat(call.made_at_utc).astimezone(live_tz)
    timing = f"Made {made_at:%b} {made_at.day}, {made_at:%I:%M %p}".replace(" 0", " ")
    if not bool(call.made_before_day):
        timing += ", after the day began, using only forecasts published by midnight"
    st.html(
        f"""
<section class="deck-card report-glass enter" style="margin-top:40px">
  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px">
    <h2 style="font-size:28px">Our call for today: {CITY.get(live_station.id, live_station.city)}</h2>
    <span style="font-family:var(--font-mono);font-size:14px;margin-left:auto">{date.fromisoformat(live_today):%a, %b} {date.fromisoformat(live_today).day}</span>
  </div>
  <dl class="score-line day-stats">{call_html}</dl>
  <p style="margin-top:14px;font-size:14px;color:var(--muted)">{timing}. Ridge regression with Model 3 uncertainty, midnight cutoff.</p>
</section>
"""
    )


# --- Past-day lookup ---------------------------------------------------------

st.html(
    """
<header class="deck-width enter" style="margin-top:40px">
  <h2 style="font-size:32px;color:var(--ink)">Look back at a day</h2>
  <p style="margin-top:8px;color:var(--muted)">Pick a city and a past date to see what the model predicted, how sure it was, and what happened. The model never trained on these dates.</p>
</header>
"""
)

test = model["test"]
city_ids = sorted(test["station_id"].unique(), key=lambda s: CITY.get(s, s))
current_city = st.session_state["atm_station"]
city_col, date_col = st.columns(2)
city_id = city_col.selectbox(
    "City",
    city_ids,
    index=city_ids.index(current_city) if current_city in city_ids else 0,
    format_func=lambda s: CITY.get(s, s),
    key=f"mvm_city_{current_city}",  # a new city in the header resets this picker
)
city_days = test[test["station_id"] == city_id].set_index("date")
first_day, last_day = date.fromisoformat(city_days.index.min()), date.fromisoformat(city_days.index.max())
# Cities can end on different dates, so pull a remembered date back into range.
if "mvm_date" in st.session_state:
    st.session_state["mvm_date"] = min(max(st.session_state["mvm_date"], first_day), last_day)
else:
    st.session_state["mvm_date"] = last_day
picked = date_col.date_input("Date", min_value=first_day, max_value=last_day, key="mvm_date")

if picked.isoformat() not in city_days.index:
    st.info("There is no verified temperature for this city on that date. Try another date.")
else:
    day = city_days.loc[picked.isoformat()]
    mu, sigma, actual = float(day["mu"]), float(day["sigma_model3"]), float(day[target_column(metric)])
    nu = model["sigma3"].nu
    half = float(std_ppf(0.9, nu)) * sigma
    lower, upper = mu - half, mu + half
    verdict = "inside" if lower <= actual <= upper else "outside"
    stats = [
        (f"Predicted {metric}", f"{mu:.1f}°", MODELS[model_family]),
        (f"Actual {metric}", f"{actual:.0f}°", f"Model missed by {abs(mu - actual):.1f}°F"),
        ("Uncertainty", f"±{half:.1f}°", "80% range"),
    ]
    stats_html = "".join(
        f'<div><dt>{name}</dt><dd class="display">{atm.render_readout(value)}</dd><p>{note}</p></div>'
        for name, value, note in stats
    )
    st.html(
        f"""
<section class="deck-card report-glass enter" style="margin-top:20px">
  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px">
    <h2 style="font-size:28px">{CITY.get(city_id, city_id)}</h2>
    <span style="font-family:var(--font-mono);font-size:14px;margin-left:auto">{picked:%a, %b} {picked.day}, {picked.year}</span>
  </div>
  <dl class="score-line day-stats">{stats_html}</dl>
  {_range_chart_html(lower, upper, mu, actual)}
  <p style="margin-top:14px;font-size:14px">The model gave an 80% chance of a {metric} between {lower:.1f}° and {upper:.1f}°. The actual {metric} landed {verdict} that range.</p>
</section>
"""
    )

    brackets = _day_brackets(metric, city_id, picked.isoformat(), mu, sigma, nu)
    if brackets:
        rows_html = "".join(
            f'<div class="bar-row" tabindex="0" aria-label="{b["name"]}: {b["p"]:.0%}{", winning bracket" if b["won"] else ""}">'
            f'<span>{b["name"]}{" ✓" if b["won"] else ""}</span>'
            '<span class="bar-track" aria-hidden="true">'
            f'<span class="bar-fill" style="left:0;width:{b["p"] * 100:.2f}%;--delay:{i * 60}ms"></span>'
            "</span>"
            f'<span class="bar-value">{atm.render_readout(format(b["p"], ".0%"))}</span>'
            "</div>"
            for i, b in enumerate(brackets)
        )
        st.html(
            f"""
<figure class="deck-card report-glass enter" style="--delay:80ms;margin:24px 0 0">
  <h2 style="font-size:28px">The model's chance for each bracket</h2>
  <figcaption style="margin:4px 0 16px;font-size:14px">Each bar shows a probability on a 0–100% scale. ✓ marks the winning bracket.</figcaption>
  <div class="bar-list">{rows_html}</div>
</figure>
"""
        )
    else:
        st.caption("Kalshi has no settled market on file for this city and date, so there are no bracket chances to show.")
