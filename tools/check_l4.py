"""Manual check for Step L4. Run from the project root:
python3 tools/check_l4.py"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data_processing import split_train_test
from src.feature_engineering import build_features, fit_baseline

hourly = pd.read_csv("data/house31_hourly.csv", index_col="datetime", parse_dates=True)
train, test = split_train_test(hourly)

baseline = fit_baseline(train)                  # learned from May-Aug only
print("Baseline (typical usage_kw per hour, first 5 hours):")
print(baseline.head().round(2))

features = build_features(hourly, baseline)
f_train, f_test = split_train_test(features)
print("\nAll features:", features.shape)
print("Train features:", f_train.shape, f_train.index.min(), "->", f_train.index.max())
print("Test features: ", f_test.shape, f_test.index.min(), "->", f_test.index.max())
print("Any missing values:", bool(features.isna().any().any()))
print("\nFeature summary (training):")
print(f_train.describe().T[["mean", "std", "min", "max"]].round(2))

# ---- Leakage test ----------------------------------------------------------
# Make September 10 times bigger. If training features do not change at all,
# training does not depend on the test month.
hourly_changed = hourly.copy()
hourly_changed.loc["2024-09-01":, ["usage_kw", "ac_kw"]] *= 10
features_changed = build_features(hourly_changed, baseline)
f_train_changed, _ = split_train_test(features_changed)
print("\nLeakage test: training features unchanged when September is changed:",
      bool(f_train.equals(f_train_changed)))
