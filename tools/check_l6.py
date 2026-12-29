"""Manual check for Step L6. Run from the project root:
python3 tools/check_l6.py"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.anomaly_model import train
from src.data_processing import split_train_test
from src.evaluation import (evaluate, evaluate_fixed_threshold, evaluate_hour_zscore,
                        inject_synthetic_anomalies)
from src.feature_engineering import build_features, fit_baseline

hourly = pd.read_csv("data/house31_hourly.csv", index_col="datetime", parse_dates=True)
train_h, _ = split_train_test(hourly)
baseline = fit_baseline(train_h)
f_train, _ = split_train_test(build_features(hourly, baseline))
bundle = train(f_train, baseline)

# Show what one injected set looks like
modified, labels = inject_synthetic_anomalies(hourly, baseline, seed=0, k=3.0)
print("Example (seed 0, k=3): injected hours, before -> after")
inj = labels[labels.is_injected]
show = pd.DataFrame({"kind": inj["kind"],
                     "before_kw": hourly.loc[inj.index, "usage_kw"].round(2),
                     "after_kw": modified.loc[inj.index, "usage_kw"].round(2)})
print(show.head(6))

SEEDS = range(5)
methods = {
    "Isolation Forest": lambda s, k: evaluate(bundle, hourly, s, k),
    "Hour z-score rule": lambda s, k: evaluate_hour_zscore(bundle, hourly, s, k),
    "Fixed threshold": lambda s, k: evaluate_fixed_threshold(bundle, train_h, hourly, s, k),
}
rows = []
for k in (2.0, 3.0, 4.0):
    for name, fn in methods.items():
        res = pd.DataFrame([fn(s, k) for s in SEEDS])
        rows.append({"k": k, "method": name,
                     "precision": res.precision.mean(), "recall": res.recall.mean(),
                     "f1": res.f1.mean(), "recall_spike": res.recall_spike.mean(),
                     "recall_drop": res.recall_drop.mean(),
                     "false_alarms": res.fp.mean()})
print("\nAverage over 5 random seeds (20 injected anomalies in September each time):")
print(pd.DataFrame(rows).round(2).to_string(index=False))

print("\nSensitivity of Isolation Forest to flag_fraction (k=3, 5 seeds):")
for frac in (0.01, 0.02, 0.05):
    b = train(f_train, baseline, flag_fraction=frac)
    res = pd.DataFrame([evaluate(b, hourly, s, 3.0) for s in SEEDS])
    print(f"  flag_fraction {frac}: precision {res.precision.mean():.2f}, "
          f"recall {res.recall.mean():.2f}, f1 {res.f1.mean():.2f}, "
          f"false alarms {res.fp.mean():.1f}")
