# Zippto Night Owl - Demand Forecast

**Author:** Shivva Santhosh

## Forecast Objective

Forecast the next four weeks of delivered night order demand by city.

## Historical Window

- Start: 2026-09-28
- End: 2026-11-22
- Historical observations: 56 days
- Historical night orders: 29,343

## Forecast Window

- Start: 2026-11-23
- End: 2026-12-20

## Model Selection

| city | selected_model | backtest_mae | backtest_rmse | backtest_wape_pct |
| --- | --- | --- | --- | --- |
| Bengaluru | Holt-Winters | 12.83 | 15.72 | 7.44 |
| Gurugram | Ridge Regression | 7.13 | 8.95 | 7.79 |
| Hyderabad | Ridge Regression | 7.57 | 9.23 | 8.71 |
| Mumbai | Holt-Winters | 14.58 | 17.97 | 9.19 |
| Overall | Seasonal Naive | 20.66 | 26.67 | 4.05 |

The independently modelled overall series is retained for comparison. Final overall predictions are reconciled from city totals.

## Model Comparison

| city | model | backtest_folds | validation_predictions | mae | rmse | wape_pct |
| --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | Seasonal Naive | 4 | 70 | 13.43 | 16.37 | 7.78 |
| Bengaluru | Holt-Winters | 4 | 70 | 12.83 | 15.72 | 7.44 |
| Bengaluru | Ridge Regression | 4 | 70 | 13.65 | 15.75 | 7.91 |
| Gurugram | Seasonal Naive | 4 | 70 | 9.06 | 11.41 | 9.9 |
| Gurugram | Holt-Winters | 4 | 70 | 7.93 | 9.89 | 8.67 |
| Gurugram | Ridge Regression | 4 | 70 | 7.13 | 8.95 | 7.79 |
| Hyderabad | Seasonal Naive | 4 | 70 | 9.54 | 11.68 | 10.99 |
| Hyderabad | Holt-Winters | 4 | 70 | 8.61 | 10.32 | 9.91 |
| Hyderabad | Ridge Regression | 4 | 70 | 7.57 | 9.23 | 8.71 |
| Mumbai | Seasonal Naive | 4 | 70 | 15.66 | 19.49 | 9.87 |
| Mumbai | Holt-Winters | 4 | 70 | 14.58 | 17.97 | 9.19 |
| Mumbai | Ridge Regression | 4 | 70 | 17.85 | 21.48 | 11.25 |
| Overall | Seasonal Naive | 4 | 70 | 20.66 | 26.67 | 4.05 |
| Overall | Holt-Winters | 4 | 70 | 27.23 | 33.26 | 5.35 |
| Overall | Ridge Regression | 4 | 70 | 26.67 | 30.84 | 5.23 |

## Business Forecast

| city | last_28_days_orders | next_28_days_forecast | forecast_change_pct | forecast_daily_average |
| --- | --- | --- | --- | --- |
| Bengaluru | 4844 | 4754.26 | -1.85 | 169.79 |
| Gurugram | 2567 | 2512.1 | -2.14 | 89.72 |
| Hyderabad | 2451 | 2254.36 | -8.02 | 80.51 |
| Mumbai | 4418 | 4403.78 | -0.32 | 157.28 |
| Overall | 14280 | 13924.5 | -2.49 | 497.3 |

## Weekly Forecast

| city | forecast_week | predicted_orders |
| --- | --- | --- |
| Bengaluru | 1 | 1192.34 |
| Bengaluru | 2 | 1189.22 |
| Bengaluru | 3 | 1187.08 |
| Bengaluru | 4 | 1185.61 |
| Gurugram | 1 | 634.74 |
| Gurugram | 2 | 630.26 |
| Gurugram | 3 | 625.79 |
| Gurugram | 4 | 621.31 |
| Hyderabad | 1 | 580.85 |
| Hyderabad | 2 | 569.34 |
| Hyderabad | 3 | 557.84 |
| Hyderabad | 4 | 546.33 |
| Mumbai | 1 | 1100.95 |
| Mumbai | 2 | 1100.95 |
| Mumbai | 3 | 1100.95 |
| Mumbai | 4 | 1100.95 |
| Overall | 1 | 3508.87 |
| Overall | 2 | 3489.77 |
| Overall | 3 | 3471.65 |
| Overall | 4 | 3454.2 |

## Methodology

- Compared Seasonal Naive, Holt-Winters and Ridge Regression.
- Used chronological rolling-origin backtesting.
- Selected models using minimum backtest WAPE.
- Refit selected models on all 56 historical days.
- Reconciled city forecasts with overall demand.

## Limitations

- Only eight weeks of post-launch history.
- Backtest folds overlap, so errors are correlated.
- Model selection and accuracy assessment use the same backtests; no independent final holdout.
- Uncertainty bands use empirical residual quantiles and are approximate.
- No calibrated overall prediction interval.
- Forecast assumes broadly unchanged pricing, promotion and operating conditions.
- Delivered orders represent realised demand, not necessarily all attempted demand.
- Holiday effects and future policy changes are not explicitly modelled.

## Business Application

Use city-level forecasts for rider scheduling, store staffing and break-even demand planning. Re-estimate forecasts when delivery pricing or night operations change.
