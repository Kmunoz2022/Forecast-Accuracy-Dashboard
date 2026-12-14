# Live forecast collection

As of 2026-12-14T03:52:25Z — complete analysis.

Expected captures: 3826. Ranking: available.

| Measure | Status | Count |
| --- | --- | ---: |
| Collection | missing | 290 |
| Collection | request_failed | 3 |
| Collection | saved | 3533 |
| Timing | daily_before_schedule | 320 |
| Timing | daily_late | 845 |
| Timing | market_late | 2368 |
| Outcome | measurement_pending | 350 |
| Outcome | ready | 4236 |

## Market openings

- High: 0 of 232 discovered station-days qualified.
- Low: 0 of 232 discovered station-days qualified.

Dates with a verified high and low at the same station: 0 (milestone: 5).

## Provider accuracy across stations

Lower mean absolute error is better. Positive bias means the forecast was too warm.

### Early daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 45 shared station-days and 6 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 2.02 | -0.91 |
| Pirate Weather | 2.31 | -1.89 |
| Open-Meteo | 2.42 | -1.79 |
| Visual Crossing | 2.47 | -2.00 |
| OpenWeather | 2.51 | -0.32 |

### Early daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 45 shared station-days and 6 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| Pirate Weather | 1.46 | +0.40 |
| NWS | 1.64 | +0.27 |
| Visual Crossing | 1.96 | +0.81 |
| OpenWeather | 2.32 | +0.38 |
| Open-Meteo | 2.83 | -2.10 |

### Late daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 149 shared station-days and 19 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.79 | -0.83 |
| Visual Crossing | 2.22 | -2.01 |
| Pirate Weather | 2.23 | -1.59 |
| OpenWeather | 2.32 | -0.45 |
| Open-Meteo | 2.50 | -1.92 |

### Late daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 149 shared station-days and 19 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.59 | +0.48 |
| Pirate Weather | 1.66 | +0.58 |
| Visual Crossing | 1.92 | +0.76 |
| OpenWeather | 2.25 | +0.13 |
| Open-Meteo | 3.03 | -2.24 |

### Late market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 204 shared station-days and 26 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.83 | -0.96 |
| Pirate Weather | 2.24 | -1.68 |
| OpenWeather | 2.32 | -0.62 |
| Visual Crossing | 2.36 | -2.13 |
| Open-Meteo | 2.83 | -2.35 |

### Late market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 204 shared station-days and 26 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.56 | +0.37 |
| Pirate Weather | 1.59 | +0.45 |
| Visual Crossing | 1.92 | +0.67 |
| OpenWeather | 2.29 | +0.30 |
| Open-Meteo | 2.95 | -2.19 |

Comparisons require identical station-days, outcome sources, capture cohort and arrivals within 10 minutes.
Scores remain unpublished until 5 common target dates are available.
Individual predictions, outcomes and errors are not included in these reports.
