"""pipeline.py
The ONLY module the GUI needs to call. It connects data processing, features
and the model, and hands back plain DataFrames and dictionaries.
"""
import pandas as pd

from .anomaly_model import build_anomaly_table, score, train
from .data_processing import load_raw, split_train_test, to_hourly, validate
from .feature_engineering import build_features, fit_baseline

DEFAULT_HOURLY = "data/house31_hourly.csv"
TRAIN_END = "2024-08-31"
TEST_START = "2024-09-01"


def load_data(path=DEFAULT_HOURLY):
    """Load a CSV for the app. Returns (hourly DataFrame, report dictionary).

    Accepts either our hourly file (column usage_kw) or the raw minute-level
    file (column 'Usage (kW)'), which is converted to hourly data.
    """
    columns = pd.read_csv(path, nrows=0).columns
    if "usage_kw" in columns:
        hourly = pd.read_csv(path, index_col="datetime", parse_dates=True)
        report = {"type": "hourly", "rows": len(hourly),
                  "start": hourly.index.min(), "end": hourly.index.max(),
                  "missing_values": int(hourly.isna().sum().sum())}
    else:
        raw = load_raw(path)                 # raises a clear error if columns are missing
        report = validate(raw)
        report["type"] = "raw (minute-level, converted to hourly)"
        hourly = to_hourly(raw)
    return hourly, report


def run_analysis(hourly, train_end=TRAIN_END, test_start=TEST_START):
    """Train on the early months and score the later month.

    Returns a dictionary:
      table    DataFrame for the GUI (actual_kw, usual_kw, score, is_anomaly, severity)
      hourly   the hourly data that was analysed
      features the test-period features (used later for explanations)
      bundle   the trained model, baseline and severity cut-offs
    """
    train_h, _ = split_train_test(hourly, train_end, test_start)
    baseline = fit_baseline(train_h)
    features = build_features(hourly, baseline)
    f_train, f_test = split_train_test(features, train_end, test_start)

    bundle = train(f_train, baseline)
    results = score(bundle, f_test)
    table = build_anomaly_table(hourly, results, baseline)
    return {"table": table, "hourly": hourly, "features": f_test, "bundle": bundle}


def summary(hourly, table):
    """Numbers for the dashboard cards (over the whole loaded period)."""
    by_hour = hourly["usage_kw"].groupby(hourly.index.hour).mean()
    return {
        "total_kwh": float(hourly["usage_kw"].sum()),   # hourly mean kW = kWh per hour
        "average_kw": float(hourly["usage_kw"].mean()),
        "peak_hour": int(by_hour.idxmax()),              # hour of day with highest average use
        "anomaly_count": int(table["is_anomaly"].sum()),
    }


def explain_anomaly(result, when):
    """Insight text for one flagged hour (`when` = timestamp or 'YYYY-MM-DD HH:MM')."""
    from .insights import explain
    return explain(result["table"], result["hourly"], when)


def find_patterns(result):
    """List of pattern sentences across all flagged hours."""
    from .insights import detect_patterns
    return detect_patterns(result["table"])
