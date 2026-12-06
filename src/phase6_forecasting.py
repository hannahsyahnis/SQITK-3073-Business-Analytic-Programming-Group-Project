"""Phase 6: Weekly sales forecasting models."""
from pathlib import Path
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from statsmodels.tsa.holtwinters import ExponentialSmoothing

BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "database" / "retail.db"
OUT_DIR = BASE_DIR / "docs" / "forecast"
HORIZON = 13  # weeks (about one quarter)


def load_weekly_sales():
    """Weekly net product sales (sales minus cancellations/returns)."""
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query(
        """SELECT invoice_date, total_sales FROM v_sales
           WHERE item_type = 'Product'
             AND transaction_status IN ('Sale', 'Cancellation/Return')""",
        conn, parse_dates=["invoice_date"])
    conn.close()
    first, last = df["invoice_date"].min(), df["invoice_date"].max()
    # Weeks run Monday to Sunday and are labelled by their Monday
    df["week"] = df["invoice_date"].dt.to_period("W-SUN").dt.start_time
    weekly = df.groupby("week")["total_sales"].sum()
    weekly = weekly.reindex(pd.date_range(weekly.index.min(), weekly.index.max(), freq="W-MON"),
                            fill_value=0.0)
    # Remove the first and last weeks if the data does not cover them fully
    if first.normalize() > weekly.index[0]:
        weekly = weekly.iloc[1:]
    if last.normalize() < weekly.index[-1] + pd.Timedelta(days=6):
        weekly = weekly.iloc[:-1]
    return weekly


# Each model sees only the training data and forecasts the next `steps` weeks
def naive(train, steps):
    return np.repeat(train.iloc[-1], steps)


def seasonal_naive(train, steps):
    """Same week of the previous year."""
    return train.iloc[-52:].iloc[:steps].to_numpy()


def moving_average(train, steps):
    return np.repeat(train.iloc[-4:].mean(), steps)


def calendar_features(dates, start):
    features = pd.DataFrame(index=dates)
    features["trend"] = (dates - start).days // 7
    for month in range(2, 13):
        features[f"month_{month}"] = (dates.month == month).astype(int)
    return features


def linear_regression(train, steps):
    """Trend plus month-of-year indicators."""
    future = pd.date_range(train.index[-1] + pd.Timedelta(weeks=1), periods=steps, freq="W-MON")
    model = LinearRegression().fit(calendar_features(train.index, train.index[0]), train)
    return model.predict(calendar_features(future, train.index[0]))


def holt_winters(train, steps):
    """Damped trend only: annual seasonality needs at least 104 training weeks."""
    model = ExponentialSmoothing(train.to_numpy(), trend="add", damped_trend=True,
                                 initialization_method="estimated").fit()
    return model.forecast(steps)


MODELS = {
    "Naive (baseline)": naive,
    "Seasonal Naive": seasonal_naive,
    "Moving Average (4 weeks)": moving_average,
    "Linear Regression": linear_regression,
    "Holt Damped Trend": holt_winters,
}


def metrics(actual, predicted):
    actual, predicted = np.asarray(actual), np.asarray(predicted)
    error = actual - predicted
    nonzero = actual != 0  # MAPE cannot be calculated when actual sales are zero
    return {
        "MAE": np.mean(np.abs(error)),
        "RMSE": np.sqrt(np.mean(error ** 2)),
        "MAPE_%": np.mean(np.abs(error[nonzero] / actual[nonzero])) * 100,
    }


def main():
    if not DB_FILE.exists():
        print("retail.db not found. Run Phase 4 first.")
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    weekly = load_weekly_sales()
    train, test = weekly.iloc[:-HORIZON], weekly.iloc[-HORIZON:]
    print(f"Complete weeks: {len(weekly)} ({weekly.index[0].date()} to {weekly.index[-1].date()})")
    print(f"Training weeks: {len(train)} ({train.index[0].date()} to {train.index[-1].date()})")
    print(f"Testing weeks : {len(test)} ({test.index[0].date()} to {test.index[-1].date()})")
    print(f"Weeks with zero sales: {[str(d.date()) for d in weekly[weekly == 0].index]}")

    # Step 1: choose the model using the TRAINING data only (3 rolling folds)
    rows = []
    folds = [len(train) - 3 * HORIZON, len(train) - 2 * HORIZON, len(train) - HORIZON]
    for name, model in MODELS.items():
        scores = [metrics(train.iloc[c:c + HORIZON], model(train.iloc[:c], HORIZON)) for c in folds]
        rows.append({"model": name, **pd.DataFrame(scores).mean().to_dict()})
    validation = pd.DataFrame(rows).sort_values("MAE").round(2)
    selected = validation.iloc[0]["model"]

    # Step 2: evaluate every model once on the unseen test weeks
    predictions = pd.DataFrame({"actual": test})
    rows = []
    for name, model in MODELS.items():
        predictions[name] = model(train, HORIZON)
        rows.append({"model": name, **metrics(test, predictions[name])})
    testing = pd.DataFrame(rows).sort_values("MAE").round(2)

    print("\nVALIDATION RESULTS (average of 3 folds, used for model selection)")
    print(validation.to_string(index=False))
    print(f"\nSelected model: {selected}")
    print("\nTEST RESULTS (unseen data)")
    print(testing.to_string(index=False))

    # Step 3: refit the selected model on all complete weeks and forecast ahead
    future_dates = pd.date_range(weekly.index[-1] + pd.Timedelta(weeks=1),
                                 periods=HORIZON, freq="W-MON")
    future = pd.DataFrame({"week": future_dates,
                           "forecast": MODELS[selected](weekly, HORIZON).round(2),
                           "model": selected})
    print("\nFUTURE FORECAST (GBP)")
    print(future[["week", "forecast"]].to_string(index=False))

    predictions = predictions.round(2).rename_axis("week").reset_index()
    history = weekly.round(2).rename("net_sales").rename_axis("week").reset_index()
    metrics_table = pd.concat([validation.assign(stage="Validation"),
                               testing.assign(stage="Test")])
    metrics_table["selected"] = (metrics_table["model"] == selected).astype(int)

    # Save results to CSV and to SQLite3 for the dashboard
    conn = sqlite3.connect(DB_FILE)
    for name, table in [("weekly_sales", history), ("forecast_test", predictions),
                        ("forecast_future", future), ("model_metrics", metrics_table)]:
        saved = table.copy()
        if "week" in saved:
            saved["week"] = saved["week"].dt.strftime("%Y-%m-%d")
        saved.to_sql(name, conn, if_exists="replace", index=False)
        saved.to_csv(OUT_DIR / f"{name}.csv", index=False)
    conn.close()

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(weekly.index, weekly, color="black", label="Actual")
    ax.plot(test.index, predictions[selected], marker="o", label=f"Test prediction: {selected}")
    ax.plot(future_dates, future["forecast"], marker="o", linestyle="--", label="Future forecast")
    ax.set_title("Weekly Net Product Sales: Actual, Predicted and Forecast (GBP)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "actual_vs_predicted.png", dpi=150)
    plt.close(fig)
    print("\nPhase 6 completed successfully.")


if __name__ == "__main__":
    main()