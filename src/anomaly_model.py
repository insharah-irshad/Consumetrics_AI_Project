"""anomaly_model.py
Step L5: train Isolation Forest, score hours, save and load the model.

Isolation Forest is UNSUPERVISED: it never sees labels. It learns what normal
hours look like from the training features and gives every hour a score.
"""
import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest

from .feature_engineering import FEATURE_COLUMNS

# Severity cut-offs are percentiles of the TRAINING scores
FLAG_FRACTION = 0.02     # the 2% most unusual training hours define "unusual"
MEDIUM_PERCENTILE = 0.995
HIGH_PERCENTILE = 0.999


def _anomaly_score(model, X):
    """Score between 0 and 1. Higher = easier to isolate = more unusual."""
    return -model.score_samples(X)          # sklearn returns the negative


def train(features_train, baseline, random_state=42, flag_fraction=FLAG_FRACTION):
    """Fit Isolation Forest on training features and set the severity cut-offs."""
    X = features_train[FEATURE_COLUMNS]
    model = IsolationForest(n_estimators=200, contamination=flag_fraction,
                            random_state=random_state)
    model.fit(X)

    train_scores = pd.Series(_anomaly_score(model, X))
    thresholds = {
        "low": float(train_scores.quantile(1 - flag_fraction)),
        "medium": float(train_scores.quantile(MEDIUM_PERCENTILE)),
        "high": float(train_scores.quantile(HIGH_PERCENTILE)),
    }
    # keep everything needed for scoring together in one dictionary
    return {"model": model, "baseline": baseline, "thresholds": thresholds}


def score(bundle, features):
    """Score hours. Returns columns: score, is_anomaly, severity."""
    scores = _anomaly_score(bundle["model"], features[FEATURE_COLUMNS])
    t = bundle["thresholds"]

    result = pd.DataFrame({"score": scores}, index=features.index)
    result["is_anomaly"] = result["score"] >= t["low"]

    def severity(s):
        if s >= t["high"]:
            return "High"
        if s >= t["medium"]:
            return "Medium"
        if s >= t["low"]:
            return "Low"
        return "Normal"

    result["severity"] = result["score"].apply(severity)
    return result


def build_anomaly_table(hourly, results, baseline):
    """Table for the GUI: actual and usual usage next to the model's result."""
    table = results.copy()
    table["actual_kw"] = hourly.loc[table.index, "usage_kw"]
    table["usual_kw"] = baseline["mean"].reindex(table.index.hour).to_numpy()
    return table[["actual_kw", "usual_kw", "score", "is_anomaly", "severity"]]


def save_model(bundle, path):
    joblib.dump(bundle, path)


def load_model(path):
    return joblib.load(path)
