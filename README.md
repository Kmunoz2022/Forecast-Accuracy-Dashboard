# Forecast Accuracy Dashboard

[Open the live dashboard](https://forecastaccuracydashboard.streamlit.app/)

This project compares daily temperature forecasts at the eight stations used by
Kalshi’s high and low temperature markets. Scheduled workflows capture forecasts
and verify them against observed temperatures or contract settlements. A separate
historical evaluation tests forecast models and can download Kalshi price snapshots
on demand for comparison. A Streamlit dashboard presents the published reports.

## Latest reports

Each workflow publishes a snapshot of the analysis. The summary shows collection
health, timing, and provider accuracy across stations. It lists providers by mean
absolute error and shows signed bias, shared station-days, and distinct target
dates for each high/low metric, capture window, and outcome source. The accuracy
file also contains station-level scores and sample counts.

| Publishing workflow | Collection summary | Provider scores |
| --- | --- | --- |
| Daily weather | [Summary](data/verification/daily/summary.md) | [Accuracy](data/verification/daily/accuracy.json) |
| Market openings | [Summary](data/verification/market/summary.md) | [Accuracy](data/verification/market/accuracy.json) |

## Run the dashboard

From the repository root, install the app dependencies once and start Streamlit:

```shell
python -m pip install -r requirements-app.txt
streamlit run streamlit_app.py
```

The **Provider accuracy** page reads the published reports in `data/verification/`. It
ranks providers by capture window, temperature and station, shows per-station error and
bias heatmaps, and tracks collection health and workflow runs. Pull the latest commits
and click **Reload files** to pick up new reports. Like the reports, this page shows
aggregate scores only.

The **Forecast model** page presents the models in `src/forecast_model/`. Pick a model
(Ridge regression or gradient boosting), an uncertainty (Model 3 or a fixed σ per city),
a prediction cutoff and a temperature in the sidebar. Then pick a station and a test-period
date. The page shows that day's source forecasts and feature pipeline, then the
prediction, its 80% range and bracket probabilities. It uses the settled Kalshi brackets
when that event is on file and marks the bracket that settled. Below that are the test
period scores against single sources and baselines, error by city, uncertainty
calibration and the candidates compared on validation. The page trains from
`data/history/dataset.csv` the same way `src/evaluate_models.py` does. The first load of
each model takes a few seconds, and the result is cached after that.

## Generate a report offline

From the repository root, use Python 3.11 or newer and install the collection
dependencies once in your Python environment. Then build the report from saved files.

```shell
python -m pip install -r requirements-collection.txt
python src/report_collection.py
```

Open `reports/live/summary.md` for the summary or `reports/live/accuracy.json` for
scores. The report command makes no network requests. Without the archive key it
uses the public forecasts and lists the excluded providers. If you have the existing
key in a local `.env`, pass `--key-file .env` to include protected forecasts.

## Documentation

| Guide | Use it to |
| --- | --- |
| [Reports and scoring](docs/reports-and-scoring.md) | Read the newest comparison, understand which station-days qualify, and interpret pending or partial scores. |
| [Forecast collection](docs/collection.md) | Configure scheduled workflows, provider credentials and retention settings, or run the collectors locally. |
| [Historical data and model evaluation](docs/model-evaluation.md) | Build the historical dataset, evaluate forecasts at each prediction cutoff, and compare results with market prices. |
| [Data and archive maintenance](data/README.md) | Look up file formats and attribution, migrate encrypted archives, or rotate the archive key. |

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
