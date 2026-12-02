# Live forecast collection

As of 2026-12-02T10:59:21Z — complete analysis.

Expected captures: 3784. Ranking: available.

| Measure | Status | Count |
| --- | --- | ---: |
| Collection | missed_before_measurement_start | 104 |
| Collection | missing | 93 |
| Collection | request_failed | 2 |
| Collection | saved | 3585 |
| Timing | daily_before_schedule | 80 |
| Timing | daily_late | 1189 |
| Timing | market_late | 2252 |
| Timing | market_near_open | 64 |
| Outcome | awaiting_outcome | 170 |
| Outcome | measurement_pending | 160 |
| Outcome | ready | 3326 |

## Market openings

- High: 0 of 232 discovered station-days qualified.
- Low: 0 of 232 discovered station-days qualified.

Dates with a verified high and low at the same station: 0 (milestone: 5).

## Provider accuracy across stations

Lower mean absolute error is better. Positive bias means the forecast was too warm.

### Late daily forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 110 shared station-days and 14 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.76 | -0.73 |
| Pirate Weather | 2.15 | -1.45 |
| Visual Crossing | 2.16 | -1.96 |
| OpenWeather | 2.41 | -0.36 |
| Open-Meteo | 2.47 | -1.83 |

### Late daily forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 109 shared station-days and 14 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.61 | +0.49 |
| Pirate Weather | 1.66 | +0.45 |
| Visual Crossing | 1.91 | +0.56 |
| OpenWeather | 2.44 | -0.11 |
| Open-Meteo | 3.10 | -2.42 |

### Late market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 137 shared station-days and 18 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.79 | -0.84 |
| Pirate Weather | 2.20 | -1.59 |
| Visual Crossing | 2.29 | -2.12 |
| OpenWeather | 2.33 | -0.51 |
| Open-Meteo | 2.67 | -2.25 |

### Late market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 136 shared station-days and 18 distinct target dates.

| Provider | Mean absolute error (°F) | Signed bias (°F) |
| --- | ---: | ---: |
| NWS | 1.57 | +0.43 |
| Pirate Weather | 1.64 | +0.54 |
| Visual Crossing | 1.91 | +0.63 |
| OpenWeather | 2.63 | -0.09 |
| Open-Meteo | 2.80 | -2.23 |

### Near-opening market forecasts · high temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

### Near-opening market forecasts · low temperatures

Verified against Kalshi settlement from The Weather Company over 0 shared station-days and 0 distinct target dates.

Waiting for 5 common target dates.

Comparisons require identical station-days, outcome sources, capture cohort and arrivals within 10 minutes.
Scores remain unpublished until 5 common target dates are available.
Individual predictions, outcomes and errors are not included in these reports.
