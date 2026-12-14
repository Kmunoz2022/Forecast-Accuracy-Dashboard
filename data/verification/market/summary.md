# Live forecast collection

As of 2026-12-14T15:34:40Z — complete analysis.

Expected captures: 3946. Ranking: available.

| Measure | Status | Count |
| --- | --- | ---: |
| Collection | missing | 330 |
| Collection | request_failed | 3 |
| Collection | saved | 3613 |
| Timing | daily_before_schedule | 320 |
| Timing | daily_late | 845 |
| Timing | market_late | 2448 |
| Outcome | measurement_pending | 240 |
| Outcome | ready | 4426 |

## Market openings

- High: 0 of 240 discovered station-days qualified.
- Low: 0 of 240 discovered station-days qualified.

Dates with a verified high and low at the same station: 0 (milestone: 5).

## Provider accuracy across stations

Lower mean absolute error is better. Positive bias means the forecast was too warm.

### Early daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 56 shared station-days and 7 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.95 | -0.84 |
| Pirate Weather | 2.22 | -1.60 |
| Open-Meteo | 2.23 | -1.51 |
| Visual Crossing | 2.34 | -1.80 |
| OpenWeather | 2.44 | -0.11 |

### Early daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 56 shared station-days and 7 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| Pirate Weather | 1.45 | +0.32 |
| NWS | 1.59 | +0.30 |
| Visual Crossing | 2.02 | +0.71 |
| OpenWeather | 2.30 | +0.37 |
| Open-Meteo | 2.95 | -2.30 |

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

Verified against Kalshi settlement from The Weather Company over 212 shared station-days and 27 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.83 | -0.90 |
| Pirate Weather | 2.24 | -1.61 |
| OpenWeather | 2.33 | -0.56 |
| Visual Crossing | 2.33 | -2.07 |
| Open-Meteo | 2.77 | -2.27 |

### Late market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 212 shared station-days and 27 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.56 | +0.37 |
| Pirate Weather | 1.59 | +0.45 |
| Visual Crossing | 1.94 | +0.67 |
| OpenWeather | 2.28 | +0.32 |
| Open-Meteo | 2.96 | -2.21 |

Comparisons require identical station-days, outcome sources, capture cohort and arrivals within 10 minutes.
Scores remain unpublished until 5 common target dates are available.
Individual predictions, outcomes and errors are not included in these reports.
