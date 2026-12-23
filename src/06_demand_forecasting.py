
"""
Zippto Night Owl - Four Week Demand Forecast
Bonus Requirement: Predictive Analytics
Author: Shivva Santhosh
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing

# ==========================================================
# 1. CONFIGURATION
# ==========================================================

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUTPUT = ROOT / "outputs"
FIGURES = OUTPUT / "figures"

OUTPUT.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

HORIZON = 28
SEASON = 7

orders = pd.read_parquet(
    PROCESSED / "orders_with_economics.parquet"
)

night = orders.loc[
    orders["since_launch"] & orders["is_night"]
].copy()

night["order_date"] = pd.to_datetime(
    night["order_date"]
).dt.normalize()

start = pd.Timestamp("2026-09-28")
end = pd.Timestamp("2026-11-22")

dates = pd.date_range(start, end, freq="D")

cities = sorted(night["city"].unique())

assert len(dates) == 56
assert len(cities) == 4
assert night["order_date"].between(start, end).all()

# ==========================================================
# 2. DAILY DEMAND AGGREGATION
# ==========================================================

daily = (
    night.groupby(["order_date", "city"])
    .size()
    .unstack(fill_value=0)
    .reindex(dates, fill_value=0)
    .reindex(columns=cities, fill_value=0)
)

daily.index.name = "date"

daily["Overall"] = daily[cities].sum(axis=1)

assert daily["Overall"].sum() == len(night)

daily.to_csv(
    OUTPUT / "daily_night_demand.csv"
)

print("=" * 70)
print("ZIP PTO NIGHT OWL - DEMAND FORECAST")
print("=" * 70)

print("\nHISTORICAL DEMAND")
print(daily.tail(7).to_string())

# ==========================================================
# 3. FORECASTING MODELS
# ==========================================================

def seasonal_naive(train, horizon):

    values = np.asarray(train, dtype=float)

    return np.resize(
        values[-SEASON:], horizon
    )


def holt_winters(train, horizon):

    model = ExponentialSmoothing(
        train.astype(float),
        trend="add",
        damped_trend=True,
        seasonal="add",
        seasonal_periods=SEASON,
        initialization_method="estimated"
    )

    fitted = model.fit(optimized=True)

    return np.asarray(
        fitted.forecast(horizon)
    )


def ridge_features(dates, origin):

    dates = pd.DatetimeIndex(dates)

    elapsed = (
        (dates - origin).days.to_numpy()
        / 7.0
    )

    weekday = dates.dayofweek.to_numpy()

    features = pd.DataFrame({
        "trend": elapsed
    })

    for day in range(7):

        features[f"weekday_{day}"] = (
            weekday == day
        ).astype(int)

    return features


def ridge_forecast(train, horizon):

    origin = train.index[0]

    future_dates = pd.date_range(
        train.index[-1] + pd.Timedelta(days=1),
        periods=horizon,
        freq="D"
    )

    X_train = ridge_features(
        train.index, origin
    )

    X_future = ridge_features(
        future_dates, origin
    )

    model = Ridge(alpha=10.0)

    model.fit(X_train, train.to_numpy())

    return model.predict(X_future)


MODELS = {
    "Seasonal Naive": seasonal_naive,
    "Holt-Winters": holt_winters,
    "Ridge Regression": ridge_forecast
}


def predict(model_name, train, horizon):

    values = MODELS[model_name](
        train, horizon
    )

    values = np.maximum(
        np.asarray(values, dtype=float), 0
    )

    assert len(values) == horizon
    assert np.isfinite(values).all()

    return values

# ==========================================================
# 4. EVALUATION METRICS
# ==========================================================

def evaluate(actual, predicted):

    actual = np.asarray(actual)
    predicted = np.asarray(predicted)

    mae = mean_absolute_error(
        actual, predicted
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual, predicted
        )
    )

    denominator = np.abs(actual).sum()

    wape = (
        100 * np.abs(
            actual - predicted
        ).sum() / denominator
        if denominator > 0 else np.nan
    )

    return mae, rmse, wape

# ==========================================================
# 5. ROLLING ORIGIN BACKTESTING
# ==========================================================

comparison_rows = []
backtest_rows = []
forecast_rows = []
selected_rows = []

future_dates = pd.date_range(
    end + pd.Timedelta(days=1),
    periods=HORIZON,
    freq="D"
)

# Train on at least four weeks.
# Forecast the remaining 28, 21, 14 and 7 days.
# Each fold uses only data available at its origin.

origins = [28, 35, 42, 49]

for city in cities + ["Overall"]:

    series = daily[city].astype(float)

    model_errors = {}

    for model_name in MODELS:

        actual_all = []
        predicted_all = []
        residuals = []

        for origin in origins:

            train = series.iloc[:origin]
            test = series.iloc[origin:]

            predicted = predict(
                model_name,
                train,
                len(test)
            )

            actual = test.to_numpy()

            actual_all.extend(actual)
            predicted_all.extend(predicted)

            residuals.extend(
                actual - predicted
            )

            for date, a, p in zip(
                test.index,
                actual,
                predicted
            ):

                backtest_rows.append({
                    "city": city,
                    "model": model_name,
                    "training_days": origin,
                    "date": date,
                    "actual": a,
                    "predicted": p,
                    "error": a - p
                })

        mae, rmse, wape = evaluate(
            actual_all, predicted_all
        )

        model_errors[model_name] = np.array(
            residuals
        )

        comparison_rows.append({
            "city": city,
            "model": model_name,
            "backtest_folds": len(origins),
            "validation_predictions":
                len(actual_all),
            "mae": mae,
            "rmse": rmse,
            "wape_pct": wape
        })

    city_results = pd.DataFrame([
        row for row in comparison_rows
        if row["city"] == city
    ])

    best = city_results.sort_values(
        ["wape_pct", "mae"]
    ).iloc[0]

    best_model = best["model"]

    selected_rows.append({
        "city": city,
        "selected_model": best_model,
        "backtest_mae": best["mae"],
        "backtest_rmse": best["rmse"],
        "backtest_wape_pct": best["wape_pct"]
    })

    print(f"\n{city}")
    print("Selected model:", best_model)
    print("WAPE:", round(best["wape_pct"], 2), "%")

    # ======================================================
    # 6. FINAL 28-DAY FORECAST
    # ======================================================

    predictions = predict(
        best_model, series, HORIZON
    )

    # Empirical residual-based uncertainty bands.
    # These are approximate, not guaranteed coverage.

    residuals = model_errors[best_model]

    lower_error, upper_error = np.quantile(
        residuals, [0.025, 0.975]
    )

    lower = np.maximum(
        predictions + min(lower_error, 0), 0
    )

    upper = predictions + max(
        upper_error, 0
    )

    for i, date in enumerate(future_dates):

        forecast_rows.append({
            "date": date,
            "city": city,
            "forecast_week": i // 7 + 1,
            "model": best_model,
            "predicted_orders": predictions[i],
            "lower_95_approx": lower[i],
            "upper_95_approx": upper[i]
        })

# ==========================================================
# 7. SAVE MODEL EVALUATION
# ==========================================================

comparison = pd.DataFrame(comparison_rows)
selected = pd.DataFrame(selected_rows)
backtest = pd.DataFrame(backtest_rows)

comparison.to_csv(
    OUTPUT / "forecast_model_comparison.csv",
    index=False
)

selected.to_csv(
    OUTPUT / "selected_forecast_models.csv",
    index=False
)

backtest.to_csv(
    OUTPUT / "forecast_backtest_results.csv",
    index=False
)

# ==========================================================
# 8. RECONCILE CITY AND OVERALL FORECASTS
# ==========================================================

forecast = pd.DataFrame(forecast_rows)

# Preserve independently modelled overall forecast
# for comparison, then use bottom-up city totals
# for the final dashboard.

direct_overall = forecast.loc[
    forecast["city"].eq("Overall")
].copy()

direct_overall.to_csv(
    OUTPUT / "direct_overall_forecast.csv",
    index=False
)

city_forecast = forecast.loc[
    forecast["city"].ne("Overall")
].copy()

overall = (
    city_forecast.groupby(
        ["date", "forecast_week"],
        as_index=False
    )["predicted_orders"]
    .sum()
)

overall["city"] = "Overall"
overall["model"] = "Bottom-up city forecast"

# Do not sum individual prediction intervals:
# cross-city forecast errors may be correlated.

overall["lower_95_approx"] = np.nan
overall["upper_95_approx"] = np.nan

forecast = pd.concat(
    [city_forecast, overall],
    ignore_index=True
)

forecast = forecast.sort_values(
    ["city", "date"]
)

forecast.to_csv(
    OUTPUT / "night_demand_forecast.csv",
    index=False
)

# ==========================================================
# 9. WEEKLY FORECAST
# ==========================================================

weekly = (
    forecast.groupby(
        ["city", "forecast_week"],
        as_index=False
    )
    .agg(
        predicted_orders=(
            "predicted_orders", "sum"
        )
    )
)

weekly.to_csv(
    OUTPUT / "weekly_demand_forecast.csv",
    index=False
)

summary_rows = []

for city in cities + ["Overall"]:

    historical = daily[city].iloc[-28:].sum()

    future = forecast.loc[
        forecast["city"].eq(city),
        "predicted_orders"
    ].sum()

    change = (
        100 * (future - historical) / historical
        if historical > 0 else np.nan
    )

    summary_rows.append({
        "city": city,
        "last_28_days_orders": historical,
        "next_28_days_forecast": future,
        "forecast_change_pct": change,
        "forecast_daily_average": future / 28
    })

summary = pd.DataFrame(summary_rows)

summary.to_csv(
    OUTPUT / "forecast_business_summary.csv",
    index=False
)

# ==========================================================
# 10. PROFESSIONAL FORECAST VISUALISATIONS
# ==========================================================

plt.style.use("dark_background")

for city in cities + ["Overall"]:

    future = forecast.loc[
        forecast["city"].eq(city)
    ].sort_values("date")

    fig, ax = plt.subplots(figsize=(13, 5))

    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")

    ax.plot(
        daily.index,
        daily[city],
        color="#38BDF8",
        linewidth=2,
        label="Historical demand"
    )

    ax.plot(
        future["date"],
        future["predicted_orders"],
        color="#34D399",
        linewidth=2.2,
        linestyle="--",
        label="Forecast demand"
    )

    if city != "Overall":

        ax.fill_between(
            future["date"],
            future["lower_95_approx"],
            future["upper_95_approx"],
            color="#34D399",
            alpha=0.15,
            label="Approximate uncertainty band"
        )

    ax.axvline(
        end,
        color="#F59E0B",
        linestyle=":",
        label="Forecast origin"
    )

    ax.set_title(
        f"Zippto Night Owl | {city} Demand Forecast",
        fontsize=15,
        fontweight="bold",
        loc="left"
    )

    ax.set_ylabel("Delivered night orders")
    ax.set_xlabel("Date")

    ax.grid(alpha=0.12)
    ax.legend(frameon=False)

    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.autofmt_xdate()
    fig.tight_layout()

    fig.savefig(
        FIGURES / f"forecast_{city.lower()}.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# ==========================================================
# 11. VALIDATION CHECKS
# ==========================================================

assert len(forecast) == (
    HORIZON * (len(cities) + 1)
)

assert not forecast.duplicated(
    ["date", "city"]
).any()

assert forecast["predicted_orders"].ge(0).all()

assert forecast["date"].min() > end

assert forecast.groupby(
    "city"
).size().eq(HORIZON).all()

city_total = forecast.loc[
    forecast["city"].ne("Overall"),
    "predicted_orders"
].sum()

overall_total = forecast.loc[
    forecast["city"].eq("Overall"),
    "predicted_orders"
].sum()

assert np.isclose(city_total, overall_total)

# ==========================================================
# 12. GENERATE FORECAST REPORT
# ==========================================================

def markdown_table(df):

    columns = list(df.columns)

    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join(
            ["---"] * len(columns)
        ) + " |"
    ]

    for row in df.round(2).itertuples(
        index=False, name=None
    ):

        lines.append(
            "| " + " | ".join(map(str, row)) + " |"
        )

    return "\n".join(lines)


report = [
    "# Zippto Night Owl - Demand Forecast",
    "",
    "**Author:** Shivva Santhosh",
    "",
    "## Forecast Objective",
    "",
    "Forecast the next four weeks of delivered "
    "night order demand by city.",
    "",
    "## Historical Window",
    "",
    f"- Start: {start.date()}",
    f"- End: {end.date()}",
    f"- Historical observations: {len(daily)} days",
    f"- Historical night orders: {len(night):,}",
    "",
    "## Forecast Window",
    "",
    f"- Start: {future_dates[0].date()}",
    f"- End: {future_dates[-1].date()}",
    "",
    "## Model Selection",
    "",
    markdown_table(selected),
    "",
    "The independently modelled overall series "
    "is retained for comparison. Final overall "
    "predictions are reconciled from city totals.",
    "",
    "## Model Comparison",
    "",
    markdown_table(comparison),
    "",
    "## Business Forecast",
    "",
    markdown_table(summary),
    "",
    "## Weekly Forecast",
    "",
    markdown_table(weekly),
    "",
    "## Methodology",
    "",
    "- Compared Seasonal Naive, Holt-Winters "
    "and Ridge Regression.",
    "- Used chronological rolling-origin backtesting.",
    "- Selected models using minimum backtest WAPE.",
    "- Refit selected models on all 56 historical days.",
    "- Reconciled city forecasts with overall demand.",
    "",
    "## Limitations",
    "",
    "- Only eight weeks of post-launch history.",
    "- Backtest folds overlap, so errors are correlated.",
    "- Model selection and accuracy assessment use "
    "the same backtests; no independent final holdout.",
    "- Uncertainty bands use empirical residual "
    "quantiles and are approximate.",
    "- No calibrated overall prediction interval.",
    "- Forecast assumes broadly unchanged pricing, "
    "promotion and operating conditions.",
    "- Delivered orders represent realised demand, "
    "not necessarily all attempted demand.",
    "- Holiday effects and future policy changes "
    "are not explicitly modelled.",
    "",
    "## Business Application",
    "",
    "Use city-level forecasts for rider scheduling, "
    "store staffing and break-even demand planning. "
    "Re-estimate forecasts when delivery pricing "
    "or night operations change.",
    ""
]

(
    OUTPUT / "forecast_summary.md"
).write_text(
    "\n".join(report),
    encoding="utf-8"
)

# ==========================================================
# 13. DISPLAY FINAL RESULTS
# ==========================================================

print("\nSELECTED FORECAST MODELS")
print(selected.round(2).to_string(index=False))

print("\nFOUR WEEK BUSINESS FORECAST")
print(summary.round(2).to_string(index=False))

print("\nWEEKLY FORECAST")
print(
    weekly.pivot(
        index="forecast_week",
        columns="city",
        values="predicted_orders"
    ).round(0).to_string()
)

print("\nFORECAST WINDOW")
print(future_dates[0].date(), "to", future_dates[-1].date())

print("\nGENERATED OUTPUT FILES")

for filename in [
    "daily_night_demand.csv",
    "forecast_model_comparison.csv",
    "selected_forecast_models.csv",
    "forecast_backtest_results.csv",
    "direct_overall_forecast.csv",
    "night_demand_forecast.csv",
    "weekly_demand_forecast.csv",
    "forecast_business_summary.csv",
    "forecast_summary.md"
]:
    print("outputs/" + filename)

print("outputs/figures/forecast_*.png")

print("\n" + "=" * 70)
print("ALL FORECAST VALIDATION CHECKS PASSED")
print("DEMAND FORECASTING COMPLETED SUCCESSFULLY")
print("=" * 70)
