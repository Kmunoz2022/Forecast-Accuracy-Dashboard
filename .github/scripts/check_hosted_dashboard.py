"""Compare the public Streamlit app with the reports checked out from main."""
import json
import os
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

URL = "https://forecastaccuracydashboard.streamlit.app/"
ROOT = Path(__file__).resolve().parents[2]


def app_frame(page, heading):
    # Community Cloud can place the running app in an iframe.
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        for frame in page.frames:
            if frame.get_by_role("heading", name=heading, exact=True).first.is_visible():
                return frame
        page.wait_for_timeout(500)
    raise TimeoutError(f"Hosted page did not display {heading!r}")


def check_ranking(browser):
    publications = ROOT / "data/verification"
    reports = [(json.loads((folder / "accuracy.json").read_text()), folder)
               for folder in (publications / "daily", publications / "market")]
    report, folder = max(reports, key=lambda pair: pair[0]["generated_at_utc"])
    group = next(g for g in report["groups"] if g["station_id"] == "all" and g["cohort"] == "daily_late"
                 and g["metric"] == "high" and g["outcome_source"] == "kalshi_settlement:The Weather Company")
    sections = (folder / "summary.md").read_text().split("\n### ")
    section = next(part for part in sections if part.startswith("Late daily forecasts · high temperatures\n")
                   and "Kalshi settlement from The Weather Company" in part)
    page = browser.new_page()
    page.goto(URL, wait_until="domcontentloaded")
    app = app_frame(page, "Forecast Accuracy Dashboard")
    generated = datetime.fromisoformat(report["generated_at_utc"]).strftime("%b %d, %Y %H:%M UTC")
    expect(app.get_by_text(f"Generated {generated}", exact=False).first).to_be_visible(timeout=15000)
    rank = app.get_by_role("tabpanel", name="Provider ranking")
    for label, value in (("Capture window", "Late daily forecasts"), ("Outcome source", "Kalshi settlement (The Weather Company)")):
        widget = rank.get_by_test_id("stSelectbox").filter(has_text=label)
        if widget.count() and value not in widget.inner_text():
            widget.get_by_role("combobox").click()
            app.get_by_role("option", name=value, exact=True).click()
    if group["status"] == "scored":
        top_row = next(line for line in section.splitlines() if line.startswith("| ") and
                       not line.startswith(("| Provider ", "| ---")))
        provider, mae, _bias = [cell.strip() for cell in top_row.strip("|").split("|")]
        for label, value in (("Most accurate", provider), ("Its mean absolute error", f"{mae} °F"),
                             ("Shared station-days", str(group["common_cases"]))):
            metric = rank.get_by_test_id("stMetric").filter(has=app.get_by_text(label, exact=True))
            expect(metric.get_by_test_id("stMetricValue")).to_have_text(value)
        message = f"{provider}, MAE {mae} °F, {group['common_cases']} shared station-days"
    else:
        expect(rank.get_by_text("Not scored yet:", exact=False)).to_be_visible()
        message = "insufficient comparable dates"
    page.close()
    return f"Late daily highs matched the {folder.name} report generated {generated}: {message}."


def check_model(browser):
    page = browser.new_page()  # Fresh visitor session, including navigation time.
    start = time.monotonic()
    page.goto(URL + "forecast_model", wait_until="domcontentloaded")
    app = app_frame(page, "Prediction")
    expect(app.get_by_text("Predicted high", exact=True)).to_be_visible(timeout=30000)
    probabilities = app.get_by_text("Bracket probabilities", exact=True)
    expect(probabilities).to_be_visible()
    expect(probabilities.locator("xpath=following::*[@data-testid='stVegaLiteChart'][1]")).to_be_visible()
    elapsed = time.monotonic() - start
    page.close()
    return f"Prediction and bracket chart loaded for the default station and test date in {elapsed:.1f}s."


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        results = [check_ranking(browser), check_model(browser)]
        browser.close()
    print("\n".join(results))
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as output:
            output.write("\n\n".join(results) + "\n")
