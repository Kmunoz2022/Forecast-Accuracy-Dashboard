"""Predict tomorrow's high in every city at both cutoffs, then score earlier predictions.

Run once each evening, before midnight Eastern:
    python src/predict_live.py

Each run:
1. Downloads the forecasts published for the days after data/history/dataset.csv, plus
   Kalshi's settled highs for recent days NOAA has not published yet (same station, and the
   same fill rule as src/build_dataset.py).
2. Trains the ridge model and Model 3 exactly as src/evaluate_models.py does (train + validation,
   before 2026) and predicts tomorrow at the 11 AM and midnight cutoffs.
3. Saves the prediction and the chance of each Kalshi bracket. Saved predictions are never
   overwritten, so the files show what the model said before each day happened.
   A day can be predicted late with --date, using only what was published by each cutoff;
   `made_before_day` is then False and the report marks it.
4. For earlier days that have settled, fills in the winning bracket and Kalshi's prices at
   each cutoff (raw, and sharpened with Model 4's weight), then prints how each side did.

The 11 AM inputs (MOS 00Z and model runs from two days earlier) are archived and unchanged
after 11 AM, so an evening run sees exactly what was published at that cutoff. The midnight
prediction uses the newest forecasts available when the script runs.

Outputs: data/live/predictions.csv (one row per day, city and cutoff) and
data/live/brackets.csv (one row per Kalshi bracket).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from backfill_history import mos_rows, open_meteo_rows, settled_value
from backfill_prices import price_row
from forecast_model.data import CITY, CUTOFFS, load_dataset, split
from forecast_model.features import build_features, target_column, uncertainty_features
from forecast_model.markets import add_model_probs, std_ppf
from forecast_model.models import candidates, fit_family
from forecast_model.uncertainty import fit_sigma
from weather_pipeline.config import load_stations
from weather_pipeline.kalshi import MONTHS, KalshiClient, load_mappings
from weather_pipeline.windows import standard_day


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET = PROJECT_ROOT / "data/history/dataset.csv"
LIVE = PROJECT_ROOT / "data/live"
FAMILY, METRIC = "ridge", "high"
MONTH_CODES = {number: name for name, number in MONTHS.items()}


def event_ticker(series: str, day: date) -> str:
    return f"{series}-{day:%y}{MONTH_CODES[day.month]}{day:%d}"


def bracket_name(kind: str, floor: float, cap: float) -> str:
    if kind == "less":
        return f"≤{cap - 1:.0f}°"
    if kind == "greater":
        return f"≥{floor + 1:.0f}°"
    return f"{floor:.0f}–{cap:.0f}°"


def event_markets(client: KalshiClient, ticker: str) -> list[dict]:
    markets = client.get("markets", event_ticker=ticker, limit=100)["markets"]
    return [m for m in markets if m.get("strike_type") in ("between", "greater", "less")]


def settled_high(markets: list[dict]) -> float | None:
    """The event's settled value, once exactly one bracket has won."""
    if sum(m.get("result") == "yes" for m in markets) != 1:
        return None
    values = {settled_value(m.get("expiration_value")) for m in markets} - {""}
    return float(values.pop()) if len(values) == 1 else None


def live_dataset(stations, mappings, client: KalshiClient, target: date) -> pd.DataFrame:
    """The training dataset plus forecasts through `target` and recent Kalshi settlements."""
    df = load_dataset(DATASET)
    obs = target_column(METRIC)
    new_rows = []
    for station in stations:
        start = date.fromisoformat(df.loc[df.station_id == station.station_id, "date"].max()) + timedelta(days=1)
        if start <= target:
            weather = {r["date"]: r for r in open_meteo_rows(station, start, target)}
            for row in mos_rows(station, start, target):
                new_rows.append({**weather.get(row["date"], {}), **row})
    if new_rows:
        df = pd.concat([df, pd.DataFrame(new_rows).replace("", np.nan)], ignore_index=True)
    df = df.sort_values(["station_id", "date"], ignore_index=True)

    # Same rule as build_dataset.py: Kalshi fills only days after the last NOAA reading.
    for mapping in mappings:
        station_id = mapping.station.station_id
        rows = df.station_id == station_id
        last_noaa = df.loc[rows & df[obs].notna(), "date"].max()
        for day in pd.date_range(date.fromisoformat(last_noaa) + timedelta(days=1), target - timedelta(days=1)):
            value = settled_high(event_markets(client, event_ticker(mapping.series, day.date())))
            if value is not None:
                df.loc[rows & (df.date == day.date().isoformat()), [obs, "obs_source"]] = [value, "kalshi"]
    return df


def predict(df: pd.DataFrame, target: date) -> dict[str, pd.DataFrame]:
    """Train like evaluate_models.py and predict `target` for every city, per cutoff."""
    result = {}
    obs = target_column(METRIC)
    for name, cutoff in CUTOFFS.items():
        frame, features = build_features(df, METRIC, cutoff)
        frame, sigma_features = uncertainty_features(frame, METRIC, cutoff)
        train, val, _ = split(frame.dropna(subset=[obs]))
        tomorrow = frame[frame.date == target.isoformat()]
        columns = features + ["station_id"]
        models = candidates(features)[FAMILY]
        fit = fit_family(models, columns, obs, train, val, tomorrow)
        sigma3 = fit_sigma(models[fit.name], columns, obs, sigma_features, train, val, tomorrow)
        half = float(std_ppf(0.9, sigma3.nu)) * sigma3.test_sigma
        result[name] = tomorrow[["station_id", "date"]].assign(
            cutoff=name, model=fit.name, mu=fit.test_pred, sigma=sigma3.test_sigma, nu=sigma3.nu,
            low_80=fit.test_pred - half, high_80=fit.test_pred + half)
    return result


def market_weights() -> dict[str, float]:
    """Model 4's recalibrated market weight per cutoff (fit on Jan-May 2026 only)."""
    weights = {}
    for name in CUTOFFS:
        metrics = json.loads((PROJECT_ROOT / f"outputs/{name}/metrics.json").read_text())
        weights[name] = metrics["kalshi_high"]["market_model"]["weights"]["market_recalibrated"]["market_p"]
    return weights


def read(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path) if path.exists() else pd.DataFrame()
    if path.name == "predictions.csv" and not frame.empty and "made_before_day" not in frame:
        frame["made_before_day"] = True  # every prediction before this column existed was on time
    return frame


def save_prediction(stations, mappings, client: KalshiClient, target: date) -> None:
    predictions, brackets = read(LIVE / "predictions.csv"), read(LIVE / "brackets.csv")
    if not predictions.empty and (predictions.date == target.isoformat()).any():
        print(f"Already predicted {target}; saved predictions are never overwritten.")
        return
    made_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    by_cutoff = predict(live_dataset(stations, mappings, client, target), target)
    new_predictions, new_brackets = [], []
    for mapping in mappings:
        markets = pd.DataFrame(event_markets(client, event_ticker(mapping.series, target)))
        for name, frame in by_cutoff.items():
            row = frame[frame.station_id == mapping.station.station_id]
            if row.empty or row.mu.isna().any():
                continue
            day_start = standard_day(target, mapping.station.timezone).start
            new_predictions.append(row.assign(made_at_utc=made_at, actual_high=np.nan,
                                              made_before_day=datetime.fromisoformat(made_at) < day_start))
            if markets.empty:
                continue
            chances = add_model_probs(markets, "model_p", [row.mu.iloc[0]] * len(markets),
                                      [row.sigma.iloc[0]] * len(markets), nu=row.nu.iloc[0])
            new_brackets.append(pd.DataFrame({
                "date": target.isoformat(), "station_id": mapping.station.station_id, "cutoff": name,
                "series": mapping.series, "event_ticker": chances.event_ticker,
                "market_ticker": chances.ticker,
                "bracket": [bracket_name(r.strike_type, r.floor_strike, r.cap_strike) for r in chances.itertuples()],
                "strike_type": chances.strike_type, "floor_strike": chances.floor_strike,
                "cap_strike": chances.cap_strike, "model_p": chances.model_p,
                "kalshi_p": np.nan, "sharpened_p": np.nan, "won": np.nan}))
    LIVE.mkdir(parents=True, exist_ok=True)
    pd.concat([predictions, *new_predictions], ignore_index=True).to_csv(LIVE / "predictions.csv", index=False)
    pd.concat([brackets, *new_brackets], ignore_index=True).to_csv(LIVE / "brackets.csv", index=False)
    print(f"Saved predictions for {target} at {made_at}.")


def score_settled(client: KalshiClient, zones: dict[str, str]) -> None:
    """Fill in winners and Kalshi's prices at each cutoff for days that have settled."""
    predictions, brackets = read(LIVE / "predictions.csv"), read(LIVE / "brackets.csv")
    if brackets.empty:
        return
    weights = market_weights()
    for (ticker, name), rows in brackets[brackets.won.isna()].groupby(["event_ticker", "cutoff"]):
        markets = {m["ticker"]: m for m in event_markets(client, ticker)}
        value = settled_high(list(markets.values()))
        if value is None:
            continue
        first = rows.iloc[0]
        prices = [price_row(client, first.series, {"market_ticker": t, "date": first.date},
                            zones[first.station_id], name) for t in rows.market_ticker]
        mid = np.array([(float(p["yes_bid"]) + float(p["yes_ask"])) / 2
                        if p["yes_bid"] != "" and p["yes_ask"] != "" else np.nan for p in prices])
        kalshi = mid / np.nansum(mid)  # normalized, as in load_priced_markets
        sharpened = kalshi ** weights[name] / np.nansum(kalshi ** weights[name])
        brackets.loc[rows.index, "kalshi_p"] = kalshi
        brackets.loc[rows.index, "sharpened_p"] = sharpened
        brackets.loc[rows.index, "won"] = [int(markets[t].get("result") == "yes") for t in rows.market_ticker]
        predictions.loc[(predictions.date == first.date) & (predictions.station_id == first.station_id),
                        "actual_high"] = value
    predictions.to_csv(LIVE / "predictions.csv", index=False)
    brackets.to_csv(LIVE / "brackets.csv", index=False)


def report() -> None:
    predictions, brackets = read(LIVE / "predictions.csv"), read(LIVE / "brackets.csv")
    if predictions.empty:
        return
    for day, rows in predictions.groupby("date"):
        print(f"\n=== {day} ===")
        for r in rows.sort_values(["station_id", "cutoff"]).itertuples():
            event = brackets[(brackets.date == day) & (brackets.station_id == r.station_id) & (brackets.cutoff == r.cutoff)]
            line = (f"{CITY[r.station_id]:<14} {r.cutoff:<8} predicted {r.mu:5.1f}°F "
                    f"(80%: {r.low_80:.0f}–{r.high_80:.0f})")
            if not event.empty:
                ours = event.loc[event.model_p.idxmax()]
                line += f" | our pick {ours.bracket} {ours.model_p:.0%}"
            if not r.made_before_day:
                line += " | made after the day began"
            if pd.notna(r.actual_high):
                line += f" | actual {r.actual_high:.0f}°F, missed by {abs(r.mu - r.actual_high):.1f}°F"
            if not event.empty and event.won.notna().all() and event.kalshi_p.notna().all():
                kalshi = event.loc[event.kalshi_p.idxmax()]
                line += f" | Kalshi pick {kalshi.bracket} {kalshi.kalshi_p:.0%}"
                line += f" | winner {event.loc[event.won == 1, 'bracket'].iloc[0]}"
            print(line)
    scored = brackets.dropna(subset=["won", "kalshi_p"])
    if not scored.empty:
        print("\nSo far (lower log loss is better):")
        for name, rows in scored.groupby("cutoff"):
            won = rows[rows.won == 1]
            losses = {c: -np.log(won[c].clip(1e-4, 1)).mean() for c in ("model_p", "kalshi_p", "sharpened_p")}
            picks = {c: rows.loc[rows.groupby("event_ticker")[c].idxmax(), "won"].mean()
                     for c in ("model_p", "kalshi_p")}
            print(f"  {name:<8} {rows.event_ticker.nunique()} events | log loss: ours {losses['model_p']:.3f}, "
                  f"Kalshi {losses['kalshi_p']:.3f}, sharpened Kalshi {losses['sharpened_p']:.3f} | "
                  f"picked the winner: ours {picks['model_p']:.0%}, Kalshi {picks['kalshi_p']:.0%}")


def main() -> int:
    tomorrow = datetime.now(ZoneInfo("America/New_York")).date() + timedelta(days=1)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", type=date.fromisoformat, default=tomorrow, help="Day to predict (default: tomorrow)")
    parser.add_argument("--stations", type=Path, default=PROJECT_ROOT / "config/stations.csv")
    parser.add_argument("--mappings", type=Path, default=PROJECT_ROOT / "config/kalshi_markets.json")
    args = parser.parse_args()
    stations = [s for s in load_stations(args.stations) if s.active]
    mappings = [m for m in load_mappings(args.mappings, stations) if m.metric == METRIC]
    client = KalshiClient()
    score_settled(client, {s.station_id: s.timezone for s in stations})
    save_prediction(stations, mappings, client, args.date)
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
