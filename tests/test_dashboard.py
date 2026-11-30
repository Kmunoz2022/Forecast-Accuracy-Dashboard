import json
from pathlib import Path
import shutil
import tempfile
import unittest

try:
    from streamlit.testing.v1 import AppTest
except ModuleNotFoundError as exc:
    if exc.name != "streamlit":
        raise
    AppTest = None

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(AppTest is None, "Streamlit app dependencies are not installed")
class NavigationTests(unittest.TestCase):
    def test_open_both_pages(self):
        page = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=120).run()
        self.assertFalse(page.exception)
        self.assertFalse(page.error)
        self.assertIn("Forecast Accuracy Dashboard", [title.value for title in page.title])
        page.switch_page("app_pages/model_dashboard.py").run()
        self.assertFalse(page.exception)
        self.assertFalse(page.error)
        self.assertTrue(page.title)


@unittest.skipIf(AppTest is None, "Streamlit app dependencies are not installed")
class ProviderPageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.page = root / "app_pages/provider_accuracy.py"
        self.page.parent.mkdir()
        shutil.copy(ROOT / "app_pages/provider_accuracy.py", self.page)
        (root / "src").symlink_to(ROOT / "src", target_is_directory=True)
        (root / "config").symlink_to(ROOT / "config", target_is_directory=True)
        self.daily = root / "data/verification/daily"
        self.daily.mkdir(parents=True)
        market = self.daily.with_name("market")
        market.mkdir()
        (market / "accuracy.json").write_text("{}")
        (market / "health.json").write_text("{broken")
        self.common = {"schema_version": 1, "generated_at_utc": "2026-11-29T15:00:00Z",
                       "status": "complete", "archive_problems": []}
        self.accuracy = {**self.common, "groups": [], "lookback_days": 30, "excluded_providers": [],
                         "ranking_status": "insufficient_common_history", "comparison_tolerance_seconds": 600,
                         "minimum_distinct_dates": 5}
        self.health = {**self.common, "snapshots": [], "runs": []}

    def publish(self):
        for name, report in (("accuracy", self.accuracy), ("health", self.health)):
            (self.daily / f"{name}.json").write_text(json.dumps(report))
        page = AppTest.from_file(str(self.page), default_timeout=40).run()
        self.assertFalse(page.exception)
        return page

    def test_incomplete_publications(self):
        page = self.publish()
        self.assertIn("Market openings workflow report unavailable.", [w.value for w in page.warning])
        self.assertTrue(page.info)
        (self.daily / "health.json").unlink()
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual("No readable published report is available.", page.error[0].value)

    def test_scores_and_freshness_follow_selection(self):
        for station in ("all", "boston_logan"):
            for source, error in (("source-a", 1), ("source-b", 3)):
                self.accuracy["groups"].append({
                    "station_id": station, "metric": "high", "cohort": "daily_late", "outcome_source": source,
                    "status": "scored", "candidate_cases": 5, "common_cases": 5, "distinct_dates": 5,
                    "missing_provider_cases": 0, "capture_time_mismatch_cases": 0,
                    "metrics": [{"provider": "nws", "mae_f": error, "bias_f": error, "within_1f": 0,
                                 "within_2f": 0, "n": 5}],
                })
        self.accuracy["ranking_status"] = "available"
        for station, hour in (("boston_logan", 11), ("miami_international", 12)):
            self.health["snapshots"].append({"station_id": station, "kind": "daily", "provider": "nws",
                                             "collection_status": "saved", "cohort": "daily_late",
                                             "captured_at_utc": f"2026-11-29T{hour}:00:00Z"})
        page = self.publish()
        page.selectbox(key="rank_source").select("source-b")
        next(s for s in page.selectbox if s.label == "Station").select("boston_logan").run()
        self.assertFalse(page.exception)
        self.assertEqual(["3.00 °F"], [m.value for m in page.metric if m.label == "Its mean absolute error"])
        self.assertEqual([3], list(page.dataframe[0].value["MAE (°F)"]))
        self.assertTrue(any("11:00 UTC" in c.value and "15:00 UTC" in c.value for c in page.caption))
        page.selectbox(key="station_source").select("source-b").run()
        self.assertFalse(page.exception)
        self.assertEqual([3], list(page.dataframe[1].value["MAE (°F)"]))
