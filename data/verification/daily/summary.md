# Live forecast collection

As of 2026-11-29T20:41:08Z — complete analysis.

Expected captures: 3776. Ranking: available.

| Measure | Status | Count |
| --- | --- | ---: |
| Collection | missed_before_measurement_start | 232 |
| Collection | missing | 13 |
| Collection | request_failed | 2 |
| Collection | saved | 3529 |
| Timing | daily_late | 1309 |
| Timing | market_late | 2156 |
| Timing | market_near_open | 64 |
| Outcome | awaiting_outcome | 10 |
| Outcome | measurement_pending | 320 |
| Outcome | ready | 3070 |

## Market openings

- High: 0 of 240 discovered station-days qualified.
- Low: 0 of 240 discovered station-days qualified.

Dates with a verified high and low at the same station: 0 (milestone: 5).

## Provider accuracy across stations

Lower mean absolute error is better. Positive bias means the forecast was too warm.

### Late daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 94 shared station-days and 12 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.69 | -0.56 |
| Visual Crossing | 2.04 | -1.82 |
| Pirate Weather | 2.09 | -1.38 |
| Open-Meteo | 2.31 | -1.56 |
| OpenWeather | 2.39 | -0.39 |

### Late daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 93 shared station-days and 12 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.57 | +0.47 |
| Pirate Weather | 1.62 | +0.37 |
| Visual Crossing | 1.94 | +0.54 |
| OpenWeather | 2.34 | -0.02 |
| Open-Meteo | 3.03 | -2.50 |

### Late market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 121 shared station-days and 16 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.74 | -0.73 |
| Pirate Weather | 2.17 | -1.56 |
| Visual Crossing | 2.21 | -2.04 |
| OpenWeather | 2.31 | -0.58 |
| Open-Meteo | 2.56 | -2.07 |

### Late market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 120 shared station-days and 16 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.52 | +0.42 |
| Pirate Weather | 1.61 | +0.49 |
| Visual Crossing | 1.94 | +0.63 |
| OpenWeather | 2.51 | -0.01 |
| Open-Meteo | 2.72 | -2.23 |

### Near-opening market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

### Near-opening market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

Comparisons require identical station-days, outcome sources, capture cohort and arrivals within 10 minutes.
Scores remain unpublished until 5 common target dates are available.
Individual predictions, outcomes and errors are not included in these reports.
