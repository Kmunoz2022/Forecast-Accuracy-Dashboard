# Live forecast collection

As of 2026-11-29T10:15:36Z — complete analysis.

Expected captures: 3656. Ranking: available.

| Measure | Status | Count |
| --- | --- | ---: |
| Collection | missed_before_measurement_start | 232 |
| Collection | missing | 13 |
| Collection | request_failed | 2 |
| Collection | saved | 3409 |
| Timing | daily_late | 1269 |
| Timing | market_late | 2076 |
| Timing | market_near_open | 64 |
| Outcome | awaiting_outcome | 170 |
| Outcome | measurement_pending | 160 |
| Outcome | ready | 2910 |

## Market openings

- High: 0 of 232 discovered station-days qualified.
- Low: 0 of 232 discovered station-days qualified.

Dates with a verified high and low at the same station: 0 (milestone: 5).

## Provider accuracy across stations

Lower mean absolute error is better. Positive bias means the forecast was too warm.

### Late daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 86 shared station-days and 11 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.70 | -0.63 |
| Visual Crossing | 2.06 | -1.83 |
| Pirate Weather | 2.15 | -1.44 |
| Open-Meteo | 2.27 | -1.47 |
| OpenWeather | 2.37 | -0.52 |

### Late daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 85 shared station-days and 11 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.61 | +0.44 |
| Pirate Weather | 1.65 | +0.33 |
| Visual Crossing | 1.95 | +0.50 |
| OpenWeather | 2.29 | -0.09 |
| Open-Meteo | 3.10 | -2.55 |

### Late market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 113 shared station-days and 15 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.74 | -0.79 |
| Pirate Weather | 2.21 | -1.63 |
| Visual Crossing | 2.25 | -2.08 |
| OpenWeather | 2.28 | -0.69 |
| Open-Meteo | 2.54 | -2.04 |

### Late market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 112 shared station-days and 15 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.55 | +0.39 |
| Pirate Weather | 1.63 | +0.46 |
| Visual Crossing | 1.94 | +0.61 |
| OpenWeather | 2.49 | -0.07 |
| Open-Meteo | 2.75 | -2.26 |

### Near-opening market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

### Near-opening market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

Comparisons require identical station-days, outcome sources, capture cohort and arrivals within 10 minutes.
Scores remain unpublished until 5 common target dates are available.
Individual predictions, outcomes and errors are not included in these reports.
