# Live forecast collection

As of 2026-12-01T02:29:11Z — complete analysis.

Expected captures: 3728. Ranking: available.

| Measure | Status | Count |
| --- | --- | ---: |
| Collection | missed_before_measurement_start | 104 |
| Collection | missing | 53 |
| Collection | request_failed | 2 |
| Collection | saved | 3569 |
| Timing | daily_before_schedule | 40 |
| Timing | daily_late | 1229 |
| Timing | market_late | 2236 |
| Timing | market_near_open | 64 |
| Outcome | awaiting_outcome | 10 |
| Outcome | measurement_pending | 320 |
| Outcome | ready | 3230 |

## Market openings

- High: 0 of 232 discovered station-days qualified.
- Low: 0 of 232 discovered station-days qualified.

Dates with a verified high and low at the same station: 0 (milestone: 5).

## Provider accuracy across stations

Lower mean absolute error is better. Positive bias means the forecast was too warm.

### Late daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 102 shared station-days and 13 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.76 | -0.71 |
| Pirate Weather | 2.13 | -1.47 |
| Visual Crossing | 2.15 | -1.95 |
| OpenWeather | 2.41 | -0.49 |
| Open-Meteo | 2.47 | -1.78 |

### Late daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 101 shared station-days and 13 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.60 | +0.46 |
| Pirate Weather | 1.64 | +0.40 |
| Visual Crossing | 1.93 | +0.55 |
| OpenWeather | 2.37 | -0.10 |
| Open-Meteo | 3.05 | -2.49 |

### Late market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 129 shared station-days and 17 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.79 | -0.83 |
| Pirate Weather | 2.19 | -1.62 |
| Visual Crossing | 2.29 | -2.13 |
| OpenWeather | 2.32 | -0.64 |
| Open-Meteo | 2.67 | -2.21 |

### Late market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 128 shared station-days and 17 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.55 | +0.41 |
| Pirate Weather | 1.62 | +0.51 |
| Visual Crossing | 1.92 | +0.63 |
| OpenWeather | 2.53 | -0.08 |
| Open-Meteo | 2.75 | -2.24 |

### Near-opening market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

### Near-opening market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

Comparisons require identical station-days, outcome sources, capture cohort and arrivals within 10 minutes.
Scores remain unpublished until 5 common target dates are available.
Individual predictions, outcomes and errors are not included in these reports.
