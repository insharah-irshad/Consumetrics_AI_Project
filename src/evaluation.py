"""evaluation.py
Step L6: honest evaluation with SYNTHETIC anomalies.

The real data has no verified anomaly labels, so we cannot measure accuracy on
real anomalies. Instead we inject spikes and drops into a copy of September at
KNOWN hours, then check how many of them the model finds.
Precision/recall/F1 from this test describe ONLY this synthetic test.

How an injected anomaly is built (size k is measured in "standard deviations
for that hour of day", using the training baseline):
  spike: usage = usual(hour) + k * std(hour)
  drop : usage = usual(hour) - k * std(hour), at least 0.05 kW
Drops are only placed at hours where the house normally uses at least 2 kW,
because a drop at an hour with little usage would not look unusual.
"""
import numpy as np
import pandas as pd

from .anomaly_model import score
from .data_processing import split_train_test
from .feature_engineering import build_features

MIN_USUAL_FOR_DROP = 2.0      # kW


def inject_synthetic_anomalies(hourly, baseline, seed=0, k=3.0, n_each=10,
                               test_start="2024-09-01", min_gap=24):
    """Return (modified copy, labels).

    labels: DataFrame with is_injected (True/False) and kind ('spike'/'drop'/'').
    Injected hours are at least min_gap hours apart.
    """
    rng = np.random.default_rng(seed)
    hours = hourly.index.hour
    usual = baseline["mean"].reindex(hours).to_numpy()
    spread = baseline["std"].reindex(hours).to_numpy()

    candidates = np.flatnonzero(hourly.index >= pd.Timestamp(test_start))
    rng.shuffle(candidates)

    chosen, spikes, drops = [], [], []
    for pos in candidates:                               # pick the spikes
        if len(spikes) < n_each and all(abs(pos - c) >= min_gap for c in chosen):
            spikes.append(pos)
            chosen.append(pos)
    for pos in candidates:                               # pick the drops
        if (len(drops) < n_each and usual[pos] >= MIN_USUAL_FOR_DROP
                and all(abs(pos - c) >= min_gap for c in chosen)):
            drops.append(pos)
            chosen.append(pos)

    modified = hourly.copy()
    u = modified.columns.get_loc("usage_kw")
    a = modified.columns.get_loc("ac_kw")
    for positions, sign in ((spikes, +1), (drops, -1)):
        old = modified.iloc[positions, u].to_numpy()
        new = np.maximum(usual[positions] + sign * k * spread[positions], 0.05)
        ratio = new / np.maximum(old, 0.05)              # keep AC in proportion
        modified.iloc[positions, a] = modified.iloc[positions, a].to_numpy() * ratio
        modified.iloc[positions, u] = new

    labels = pd.DataFrame({"is_injected": False, "kind": ""}, index=hourly.index)
    for positions, name in ((spikes, "spike"), (drops, "drop")):
        labels.iloc[positions, labels.columns.get_loc("is_injected")] = True
        labels.iloc[positions, labels.columns.get_loc("kind")] = name
    return modified, labels


def _metrics(y_true, y_pred, kind):
    tp = int((y_true & y_pred).sum())
    fp = int((~y_true & y_pred).sum())
    fn = int((y_true & ~y_pred).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "recall_spike": float(y_pred[kind == "spike"].mean()),
            "recall_drop": float(y_pred[kind == "drop"].mean())}


def evaluate(bundle, hourly, seed=0, k=3.0, n_each=10):
    """Isolation Forest: inject anomalies, score September, compare with labels."""
    modified, labels = inject_synthetic_anomalies(hourly, bundle["baseline"],
                                                  seed, k, n_each)
    features = build_features(modified, bundle["baseline"])
    _, f_test = split_train_test(features)
    y_true = labels["is_injected"].reindex(f_test.index)
    kind = labels["kind"].reindex(f_test.index)
    return _metrics(y_true, score(bundle, f_test)["is_anomaly"], kind)


def evaluate_fixed_threshold(bundle, train_hourly, hourly, seed=0, k=3.0,
                             n_each=10, quantile=0.98):
    """Comparison: a fixed rule, flag any hour above the training 98th percentile."""
    modified, labels = inject_synthetic_anomalies(hourly, bundle["baseline"],
                                                  seed, k, n_each)
    limit = train_hourly["usage_kw"].quantile(quantile)
    test = modified.loc["2024-09-01":]
    y_true = labels["is_injected"].reindex(test.index)
    kind = labels["kind"].reindex(test.index)
    return _metrics(y_true, test["usage_kw"] > limit, kind)


def evaluate_hour_zscore(bundle, hourly, seed=0, k=3.0, n_each=10, z_limit=3.0):
    """Comparison: a simple hour-aware rule, flag if |z-score vs the hour baseline| > 3."""
    modified, labels = inject_synthetic_anomalies(hourly, bundle["baseline"],
                                                  seed, k, n_each)
    features = build_features(modified, bundle["baseline"])
    _, f_test = split_train_test(features)
    y_true = labels["is_injected"].reindex(f_test.index)
    kind = labels["kind"].reindex(f_test.index)
    return _metrics(y_true, f_test["dev_hour_baseline"].abs() > z_limit, kind)
