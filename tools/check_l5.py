"""Manual check for Step L5. Run from the project root:
python3 tools/check_l5.py"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.anomaly_model import (build_anomaly_table, load_model, save_model, score,
                           train)
from src.data_processing import split_train_test
from src.feature_engineering import build_features, fit_baseline

hourly = pd.read_csv("data/house31_hourly.csv", index_col="datetime", parse_dates=True)
train_h, test_h = split_train_test(hourly)
baseline = fit_baseline(train_h)
features = build_features(hourly, baseline)
f_train, f_test = split_train_test(features)

bundle = train(f_train, baseline)
print("Severity cut-offs (from training scores):")
for name, value in bundle["thresholds"].items():
    print(f"  {name}: {value:.3f}")

res_train = score(bundle, f_train)
res_test = score(bundle, f_test)
print("\nFlagged hours in TRAINING (May-Aug):", int(res_train.is_anomaly.sum()),
      "of", len(res_train))
print("Flagged hours in TEST (September):  ", int(res_test.is_anomaly.sum()),
      "of", len(res_test))
print("\nSeverity counts in September:")
print(res_test["severity"].value_counts())

table = build_anomaly_table(hourly, res_test, baseline)
print("\nTop 10 most unusual September hours:")
print(table.sort_values("score", ascending=False).head(10).round(2))

flagged = table[table.is_anomaly]
print("\nFlagged September hours by hour of day:")
print(flagged.index.hour.value_counts().sort_index().to_string())
print("\nFlagged: actual ABOVE usual:", int((flagged.actual_kw > flagged.usual_kw).sum()),
      "| BELOW usual:", int((flagged.actual_kw < flagged.usual_kw).sum()))

# Same random_state must give the same result
bundle2 = train(f_train, baseline)
same = score(bundle2, f_test)["score"].equals(res_test["score"])
print("\nRepeatable with the same random_state:", same)

save_model(bundle, "models/isolation_forest.joblib")
loaded = load_model("models/isolation_forest.joblib")
print("Saved and reloaded model gives same scores:",
      score(loaded, f_test)["score"].equals(res_test["score"]))
