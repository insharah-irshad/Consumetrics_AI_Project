"""Creates FAKE hourly data and FAKE anomaly results so teammates can build
charts and the GUI before the real pipeline exists.
Never use these files in the report or the demo results."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
idx = pd.date_range("2024-05-01", "2024-09-30 23:00", freq="h", name="datetime")
hour = idx.hour.values

usage = np.clip(2.5 + 1.2 * np.sin((hour - 14) / 24 * 2 * np.pi)
                + rng.normal(0, 0.3, len(idx)), 0.3, None)
hourly = pd.DataFrame({
    "usage_kw": usage,
    "ac_kw": usage * 0.5,
    "kitchen_kw": 0.2 + rng.random(len(idx)) * 0.1,
}, index=idx)

test = hourly.loc["2024-09-01":].copy()
pick = rng.choice(len(test), 15, replace=False)
test.iloc[pick, 0] *= 2.2          # make 15 fake spikes in usage_kw
hourly.loc[test.index, "usage_kw"] = test["usage_kw"]

score = rng.uniform(0.0, 0.3, len(test))
score[pick] = rng.uniform(0.55, 0.8, len(pick))
result = pd.DataFrame({"score": score}, index=test.index)
result["is_anomaly"] = result["score"] > 0.5
result["severity"] = pd.cut(result["score"], [-1, 0.5, 0.6, 0.7, 2],
                            labels=["Normal", "Low", "Medium", "High"]).astype(str)

hourly.to_csv("data/dummy/dummy_hourly.csv")
result.to_csv("data/dummy/dummy_anomalies.csv")
print(hourly.shape, result.shape, result["is_anomaly"].sum())
