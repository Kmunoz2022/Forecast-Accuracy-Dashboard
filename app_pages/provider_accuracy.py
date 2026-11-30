"""Provider accuracy page: the published forecast accuracy and collection health reports.

The page reads only the aggregate files under data/verification/. It never opens the
forecast archives, so it shows no individual predictions, outcomes, or errors.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from app_pages.presentation import COOL, INK, PALE, TEAL, WARM, report_header, show_chart, temperature_control  # noqa: E402
from weather_pipeline.config import load_stations  # noqa: E402
from weather_pipeline.live_report import CAPTURE_WINDOWS, PROVIDER_NAMES  # noqa: E402

REPORTS = {"daily": "Daily weather workflow", "market": "Market openings workflow"}
SOURCE_NAMES = {"noaa_ncei_daily_summaries": "NOAA NCEI Daily Summaries"}
COLLECTION_STATUSES = {
    "saved": "Saved", "missing": "Missing", "request_failed": "Request failed",
    "missed_before_measurement_start": "Missed before measurement start",
    "encrypted_archive_unavailable": "Encrypted archive unavailable",
    "saved_archive_missing": "Saved, archive missing",
}

COLORS = {"ink": INK, "bar": TEAL, "cold": COOL, "warm": WARM, "mid": "#f0f3ef",
          "seq": ["#dfefea", "#145754"], "kinds": [TEAL, WARM],
          "good": TEAL, "warning": "#bd8a3e", "serious": "#aa532d", "critical": "#a43948"}


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def load_report(folder: Path, file_times: tuple[int, int]) -> tuple[dict, dict]:
    """Cache a matched pair, invalidating it when either file changes."""
    accuracy = json.loads((folder / "accuracy.json").read_text(encoding="utf-8"))
    health = json.loads((folder / "health.json").read_text(encoding="utf-8"))
    for report in (accuracy, health):
        if report["schema_version"] != 1:
            raise ValueError("Unsupported report format")
        utc_label(report["generated_at_utc"])
    if accuracy["generated_at_utc"] != health["generated_at_utc"]:
        raise ValueError("Report timestamps differ")
    if not all(isinstance(rows, list) for rows in (accuracy["groups"], health["snapshots"], health["runs"])):
        raise ValueError("Invalid report contents")
    return accuracy, health


@st.cache_data(show_spinner=False)
def station_names() -> dict[str, str]:
    stations = load_stations(ROOT / "config" / "stations.csv")
    return {"all": "All stations", **{s.station_id: f"{s.city} ({s.nws_station_id})" for s in stations}}


def provider_name(key: str) -> str:
    return PROVIDER_NAMES.get(key, key)


def window_name(key: str) -> str:
    return CAPTURE_WINDOWS.get(key, key)


def source_name(key: str) -> str:
    if key.startswith("kalshi_settlement:"):
        return "Kalshi settlement (" + key.split(":", 1)[1] + ")"
    return SOURCE_NAMES.get(key, key)


def select_source(rows: pd.DataFrame, key: str) -> pd.DataFrame:
    sources = sorted(rows["source"].unique())
    if len(sources) <= 1:
        return rows
    source = st.selectbox("Outcome source", sources, format_func=source_name, key=key)
    return rows[rows["source"] == source]


def utc_label(text: str | None) -> str:
    if not text:
        return "unknown"
    return datetime.fromisoformat(text.replace("Z", "+00:00")).strftime("%b %d, %Y %H:%M UTC")


def metrics_frame(groups: list[dict]) -> pd.DataFrame:
    """Flatten score groups into one row per provider and group."""
    names = station_names()
    rows = []
    for g in groups:
        for m in g["metrics"]:
            rows.append({
                "cohort": g["cohort"], "metric": g["metric"], "station_id": g["station_id"],
                "station": names.get(g["station_id"], g["station_id"]),
                "source": g["outcome_source"], "status": g["status"],
                "provider_id": m["provider"], "Provider": provider_name(m["provider"]),
                "MAE (°F)": m["mae_f"], "Bias (°F)": m["bias_f"],
                "Within 1°F": m["within_1f"], "Within 2°F": m["within_2f"], "Cases": m["n"],
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def mae_chart(df: pd.DataFrame, colors: dict) -> alt.Chart:
    order = df.sort_values("MAE (°F)")["Provider"].tolist()
    base = alt.Chart(df).encode(
        y=alt.Y("Provider:N", sort=order, title=None),
        x=alt.X("MAE (°F):Q", title="Mean absolute error (°F)", axis=alt.Axis(tickCount=5),
                scale=alt.Scale(domain=[0, max(1.0, float(df["MAE (°F)"].max()) * 1.22)], nice=False)),
        tooltip=["Provider", alt.Tooltip("MAE (°F):Q", format=".2f"),
                 alt.Tooltip("Bias (°F):Q", format="+.2f"), alt.Tooltip("Within 2°F:Q", format=".0%"),
                 "Cases"],
    )
    bars = base.mark_bar(cornerRadiusEnd=3, height=15).encode(
        color=alt.condition(alt.datum["MAE (°F)"] == float(df["MAE (°F)"].min()),
                            alt.value(colors["bar"]), alt.value(PALE)))
    labels = base.mark_text(align="left", dx=6, color=colors["ink"]).encode(text=alt.Text("MAE (°F):Q", format=".2f"))
    return (bars + labels).properties(height=37 * len(df) + 12)


def bias_chart(df: pd.DataFrame, colors: dict) -> alt.Chart:
    limit = max(1.0, float(df["Bias (°F)"].abs().max()) * 1.38)
    order = df.sort_values("MAE (°F)")["Provider"].tolist()
    base = alt.Chart(df).encode(
        y=alt.Y("Provider:N", sort=order, title=None),
        tooltip=["Provider", alt.Tooltip("Bias (°F):Q", format="+.2f"), "Cases"],
    )
    rule = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#536e70", strokeDash=[3, 3]).encode(x="x:Q")
    bars = base.mark_bar(height=3).encode(
        x=alt.X("Bias (°F):Q", title="Signed bias (°F)", axis=alt.Axis(tickCount=5),
                scale=alt.Scale(domain=[-limit, limit])),
        color=alt.condition(alt.datum["Bias (°F)"] > 0, alt.value(colors["warm"]), alt.value(colors["cold"])),
    )
    tips = base.mark_point(filled=True, size=68).encode(
        x="Bias (°F):Q",
        color=alt.condition(alt.datum["Bias (°F)"] > 0, alt.value(colors["warm"]), alt.value(colors["cold"])))
    text = dict(x="Bias (°F):Q", text=alt.Text("Bias (°F):Q", format="+.2f"))
    warm = base.mark_text(align="left", dx=10, color=colors["ink"]).encode(**text).transform_filter(alt.datum["Bias (°F)"] > 0)
    cold = base.mark_text(align="right", dx=-10, color=colors["ink"]).encode(**text).transform_filter(alt.datum["Bias (°F)"] <= 0)
    return (rule + bars + tips + warm + cold).properties(height=37 * len(df) + 12)


def heatmap(df: pd.DataFrame, field: str, colors: dict, *, diverging: bool) -> alt.Chart:
    fmt = "+.1f" if diverging else ".1f"
    limit = max(1.0, float(df[field].abs().max()))
    if diverging:
        scale = alt.Scale(domain=[-limit, 0, limit], range=[colors["cold"], colors["mid"], colors["warm"]])
    else:
        scale = alt.Scale(range=colors["seq"], zero=True)
    provider_order = (df.groupby("Provider")["MAE (°F)"].mean().sort_values().index.tolist())
    base = alt.Chart(df).encode(
        x=alt.X("Provider:N", sort=provider_order, title=None,
                axis=alt.Axis(orient="top", labelAngle=-50, labelOverlap=False)),
        y=alt.Y("station:N", title=None, axis=alt.Axis(
            labelExpr=r"width < 350 ? replace(datum.label, /.*\(([^)]+)\)$/, '$1') : datum.label")),
    )
    cells = base.mark_rect(stroke="transparent", strokeWidth=2, cornerRadius=3).encode(
        color=alt.Color(f"{field}:Q", scale=scale, title=field,
                        legend=alt.Legend(orient="bottom", gradientLength=110)),
        tooltip=["station", "Provider", alt.Tooltip(f"{field}:Q", format=fmt), "Cases"],
    )
    text = base.mark_text(fontSize=12).encode(
        text=alt.Text(f"{field}:Q", format=fmt),
        color=alt.condition(f"contrast(scale('color', datum['{field}']), 'white') > "
                            f"contrast(scale('color', datum['{field}']), '#051517')",
                            alt.value("white"), alt.value("#051517")),
    )
    return (cells + text).properties(height=38 * df["station"].nunique() + 55,
                                     padding={"left": 0, "right": 12, "top": 0, "bottom": 0})


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

colors = COLORS

loaded = {}
for workflow, label in REPORTS.items():
    folder = ROOT / "data" / "verification" / workflow
    try:
        times = tuple((folder / name).stat().st_mtime_ns for name in ("accuracy.json", "health.json"))
        loaded[workflow] = load_report(folder, times)
    except (OSError, ValueError, KeyError, TypeError):
        st.warning(f"{label} report unavailable.")
if not loaded:
    st.error("No readable published report is available.")
    st.stop()

newest = max(loaded, key=lambda k: loaded[k][0]["generated_at_utc"])

hero = st.container(key="report_hero")
with st.container(key="publication", horizontal=True, vertical_alignment="center"):
    metadata = st.container()
    with st.container(key="report_actions"):
        with st.popover("Reports", icon=":material/tune:"):
            kind = st.radio("Published by", list(loaded), index=list(loaded).index(newest),
                            format_func=lambda k: REPORTS[k] + (" (newest)" if k == newest else ""),
                            help="Each workflow publishes a full snapshot of both daily and market forecasts.")
            st.caption(f"Analysis status · {loaded[kind][0]['status']}")
            if st.button("Reload files", icon=":material/refresh:", width="stretch"):
                st.cache_data.clear()
                st.rerun()
    accuracy, health = loaded[kind]
    metadata.caption(f"Generated {utc_label(accuracy['generated_at_utc'])}")

report_header(hero, context=f"{accuracy['lookback_days']}-day verification report",
              title="Provider accuracy",
              description="Track high and low forecast errors across eight U.S. stations.")
if accuracy["excluded_providers"]:
    st.warning("Excluded providers: " + ", ".join(map(provider_name, accuracy["excluded_providers"])))
if accuracy["archive_problems"]:
    st.warning(f"{len(accuracy['archive_problems'])} archive problems. See the Collection health tab.")

if accuracy["ranking_status"] == "blocked_by_unreadable_archive":
    st.error("An unreadable public archive blocks fair comparison in this report.")

scores = metrics_frame(accuracy["groups"])
tab_rank, tab_station, tab_health = st.tabs(["Provider ranking", "By station", "Collection health"])

# --- Provider ranking -------------------------------------------------------
with tab_rank:
    if scores.empty:
        st.info("Waiting for comparable forecasts with verified outcomes.")
    else:
        cohorts = sorted(scores["cohort"].unique(), key=lambda c: list(CAPTURE_WINDOWS).index(c)
                         if c in CAPTURE_WINDOWS else 99)
        with st.container(key="rank_filters"):
            c1, c2, c3 = st.columns([2, 1, 2])
            cohort = c1.selectbox("Capture window", cohorts, format_func=window_name,
                                  help="When the forecast was captured relative to the schedule or the market opening.")
            metric = temperature_control(c2, key="rank_metric")
            names = station_names()
            station_ids = [s for s in names if s in set(scores["station_id"])]
            station = c3.selectbox("Station", station_ids, format_func=lambda s: names.get(s, s))

            view = scores[(scores["cohort"] == cohort) & (scores["metric"] == metric) &
                          (scores["station_id"] == station)]
            view = select_source(view, "rank_source")
        source = view["source"].iloc[0] if not view.empty else None
        group = next((g for g in accuracy["groups"]
                      if (g["cohort"], g["metric"], g["station_id"], g["outcome_source"]) ==
                      (cohort, metric, station, source)), None)
        captures = (row["captured_at_utc"] for row in health["snapshots"]
                    if row.get("captured_at_utc") and row.get("quality") != "capture_time_unverified"
                    and row.get("cohort") == cohort and (station == "all" or row["station_id"] == station))
        latest_capture = max(captures, key=datetime.fromisoformat, default=None)
        # Keep freshness attached to the selected comparison, including pending groups.
        freshness = (f"Latest capture {utc_label(latest_capture)} · "
                     f"Report generated {utc_label(accuracy['generated_at_utc'])}")

        if group is None:
            st.info("No forecasts in this combination yet.")
        elif group["status"] != "scored":
            need = accuracy["minimum_distinct_dates"]
            st.info(f"Not scored yet: scores need {need} shared target dates and this group has "
                    f"{group['distinct_dates']}. {group['candidate_cases']} candidate station-days, "
                    f"{group['missing_provider_cases']} missing at least one provider, "
                    f"{group['capture_time_mismatch_cases']} captured too far apart.")
        else:
            best = view.sort_values("MAE (°F)").iloc[0]
            with st.container(key="rank_metrics"):
                k1, k2, k3, k4 = st.columns(4)
                k1.metric("Most accurate", best["Provider"])
                k2.metric("Lowest MAE", f"{best['MAE (°F)']:.2f} °F",
                          help="Average size of the miss, ignoring direction.")
                k3.metric("Shared station-days", group["common_cases"],
                          help="Cases where every provider in the roster had a forecast captured within 10 minutes of the others.")
                k4.metric("Distinct target dates", group["distinct_dates"])

            left, right = st.columns(2)
            with left, st.container(key="error_panel"):
                st.subheader("Mean absolute error")
                st.caption("Lower values indicate a closer forecast.")
                show_chart(mae_chart(view, colors))
            with right, st.container(key="bias_panel"):
                st.subheader("Signed bias")
                st.caption("Negative is too cool. Positive is too warm.")
                show_chart(bias_chart(view, colors))

            st.subheader("Provider scorecard")
            table = view.sort_values("MAE (°F)")[
                ["Provider", "MAE (°F)", "Bias (°F)", "Within 1°F", "Within 2°F", "Cases"]]
            st.dataframe(
                table, hide_index=True, width="stretch",
                column_config={
                    "MAE (°F)": st.column_config.NumberColumn(format="%.2f"),
                    "Bias (°F)": st.column_config.NumberColumn(format="%+.2f"),
                    "Within 1°F": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
                    "Within 2°F": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
                },
            )
            st.caption(f"Verified against {source_name(group['outcome_source'])}. "
                       f"{group['candidate_cases']} candidate station-days, {group['common_cases']} shared "
                       f"by every provider. {group['missing_provider_cases']} were missing a provider, "
                       f"and {group['capture_time_mismatch_cases']} had captures more than "
                       f"{accuracy['comparison_tolerance_seconds'] // 60} minutes apart.")

        st.caption(freshness)

# --- By station -------------------------------------------------------------
with tab_station:
    scored = scores if scores.empty else scores[(scores["status"] == "scored") & (scores["station_id"] != "all")]
    if scored.empty:
        st.info("No station has enough shared target dates to score yet.")
    else:
        with st.container(key="station_filters"):
            s1, s2 = st.columns([2, 1])
            s_cohort = s1.selectbox("Capture window", sorted(scored["cohort"].unique()), format_func=window_name,
                                    key="station_cohort")
            s_metric = temperature_control(s2, key="station_metric")
            grid = scored[(scored["cohort"] == s_cohort) & (scored["metric"] == s_metric)]
            grid = select_source(grid, "station_source")
        if grid.empty:
            st.info("No scored stations in this combination yet.")
        else:
            left, right = st.columns(2)
            with left, st.container(key="station_error"):
                st.subheader("Mean absolute error (°F)")
                show_chart(heatmap(grid, "MAE (°F)", colors, diverging=False))
            with right, st.container(key="station_bias"):
                st.subheader("Signed bias (°F)")
                show_chart(heatmap(grid, "Bias (°F)", colors, diverging=True))
            st.caption("Each station is scored on its own shared station-days, so sample sizes differ "
                       "by station. Hover a cell for its case count. Stations without enough shared "
                       "target dates are left out.")
            with st.expander("Station scorecard"):
                st.dataframe(
                    grid[["station", "Provider", "MAE (°F)", "Bias (°F)", "Within 2°F", "Cases"]]
                    .sort_values(["station", "MAE (°F)"]),
                    hide_index=True, width="stretch",
                    column_config={"MAE (°F)": st.column_config.NumberColumn(format="%.2f"),
                                   "Bias (°F)": st.column_config.NumberColumn(format="%+.2f"),
                                   "Within 2°F": st.column_config.NumberColumn(format="percent")},
                )

# --- Collection health ------------------------------------------------------
with tab_health:
    snaps = pd.DataFrame(health["snapshots"])
    if snaps.empty:
        st.info("No expected captures in this lookback window.")
    else:
        snaps["Provider"] = snaps["provider"].map(provider_name)
        snaps["Status"] = snaps["collection_status"].map(lambda s: COLLECTION_STATUSES.get(s, s))
        saved = int((snaps["collection_status"] == "saved").sum())
        outcomes = pd.Series([s for o in snaps.get("outcomes", pd.Series(dtype=object)).dropna()
                              for s in o.values()])
        with st.container(key="health_metrics"):
            h1, h2, h3, h4 = st.columns(4)
            h1.metric("Expected captures", f"{len(snaps):,}")
            h2.metric("Saved", f"{saved / len(snaps):.1%}", help=f"{saved} of {len(snaps)}")
            h3.metric("Outcomes ready", f"{int((outcomes == 'ready').sum()):,}")
            h4.metric("Awaiting measurement", int(outcomes.isin(["measurement_pending", "awaiting_outcome"]).sum()))

        with st.container(key="health_chart"):
            st.subheader("Capture status by provider")
            status_colors = {"Saved": colors["good"], "Missed before measurement start": colors["warning"],
                             "Missing": colors["serious"], "Request failed": colors["critical"]}
            counts = snaps.groupby(["Provider", "Status"]).size().reset_index(name="Captures")
            domain = [s for s in status_colors if s in set(counts["Status"])] + sorted(
                set(counts["Status"]) - set(status_colors))
            rng = [status_colors.get(s, "#9c9c9c") for s in domain]
            stacked = alt.Chart(counts).mark_bar(stroke=None, height={"band": 0.6}).encode(
                y=alt.Y("Provider:N", title=None),
                x=alt.X("Captures:Q", stack="normalize", title="Share of expected captures",
                        axis=alt.Axis(format="%", tickCount=5)),
                color=alt.Color("Status:N", scale=alt.Scale(domain=domain, range=rng),
                                legend=alt.Legend(orient="bottom", title=None, columns=1, direction="vertical",
                                                  labelLimit=260)),
                order=alt.Order("status_rank:Q"),
                tooltip=["Provider", "Status", "Captures"],
            ).transform_calculate(status_rank=f"indexof({json.dumps(domain)}, datum.Status)")
            show_chart(stacked.properties(height=46 * counts["Provider"].nunique() + 40))

        kinds = st.columns(2)
        for col, (label, field) in zip(kinds, (("Collection kind", "kind"), ("Capture window", "cohort"))):
            with col:
                tally = snaps.get(field, pd.Series(dtype=str)).dropna().map(window_name if field == "cohort" else REPORTS.get)
                st.dataframe(tally.value_counts().rename_axis(label).reset_index(name="Captures"),
                             hide_index=True, width="stretch")

        runs = pd.DataFrame(health["runs"])
        if not runs.empty:
            st.subheader("Workflow runs")
            runs["Started"] = pd.to_datetime(runs["collector_started_at_utc"], utc=True)
            runs["Workflow"] = runs["kind"].map({"daily": "Daily weather", "market": "Market openings"})
            runs["Collector (s)"] = runs["collector_seconds"]
            failed = runs[runs["status"] != "completed"]
            r1, r2 = st.columns(2)
            r1.metric("Runs in window", len(runs))
            r2.metric("Failed runs", len(failed))
            dots = alt.Chart(runs).mark_circle(size=80, opacity=0.85, stroke="white", strokeWidth=1).encode(
                x=alt.X("Started:T", title=None),
                y=alt.Y("Collector (s):Q", title="Collector duration (s)"),
                color=alt.Color("Workflow:N", scale=alt.Scale(domain=["Daily weather", "Market openings"],
                                                              range=colors["kinds"]),
                                legend=alt.Legend(orient="top", title=None)),
                shape=alt.Shape("status:N", legend=alt.Legend(orient="top", title="Status")),
                tooltip=["Workflow", alt.Tooltip("Started:T", format="%b %d %H:%M UTC"), "status",
                         alt.Tooltip("Collector (s):Q", format=".1f"), "trigger", "workflow_url"],
            )
            show_chart(dots.properties(height=280))
            if not failed.empty:
                st.dataframe(
                    failed[["Workflow", "Started", "failure_count", "workflow_url"]],
                    hide_index=True, width="stretch",
                    column_config={"workflow_url": st.column_config.LinkColumn("Run", display_text="Open"),
                               "Started": st.column_config.DatetimeColumn(format="MMM D, HH:mm [UTC]"),
                                   "failure_count": "Failures"},
                )

        coverage = accuracy.get("near_open_coverage", {})
        if coverage and coverage.get("status") != "unavailable":
            st.subheader("Market-opening coverage")
            m = coverage["metrics"]
            o1, o2, o3 = st.columns(3)
            o1.metric("High: qualified station-days",
                      f"{m['high']['qualified_station_days']} / {m['high']['expected_station_days']}")
            o2.metric("Low: qualified station-days",
                      f"{m['low']['qualified_station_days']} / {m['low']['expected_station_days']}")
            o3.metric("Paired high+low dates", f"{coverage['paired_dates']} / {coverage['required_dates']}",
                      help="Dates with a verified high and low at the same station. Near-opening scores "
                           "publish once this reaches the milestone.")

        if health["archive_problems"]:
            with st.expander(f"Archive problems ({len(health['archive_problems'])})"):
                st.dataframe(pd.DataFrame(health["archive_problems"]), hide_index=True,
                             width="stretch")

st.divider()
st.caption(f"Comparisons require identical station-days, the same outcome source and capture window, and "
           f"captures within {accuracy['comparison_tolerance_seconds'] // 60} minutes. Scores stay unpublished "
           f"until {accuracy['minimum_distinct_dates']} shared target dates exist. This app shows aggregates only.")
