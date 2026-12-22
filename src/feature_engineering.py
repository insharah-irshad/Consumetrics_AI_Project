"""feature_engineering.py
Step L4: turn hourly usage into features for Isolation Forest.

Rule: anything LEARNED from data (the baseline) comes from the training months
only. Every other feature looks only at the PAST (earlier hours), never at the
future.
"""
import pandas as pd

FEATURE_COLUMNS = [
    "usage_kw",
    "hour",
    "diff_1h",
    "diff_24h",
    "roll_24h_mean",
    "dev_hour_baseline",
    "dev_recent_same_hour",
    "ac_share",
]


def fit_baseline(train):
    """Learn the typical usage for each hour of the day from TRAINING data only."""
    by_hour = train["usage_kw"].groupby(train.index.hour)
    return pd.DataFrame({"mean": by_hour.mean(), "std": by_hour.std()})


def build_features(hourly, baseline):
    """Build one row of features for every hour (needs 7 days of history).

    Pass the full hourly data (train + test together) so that early test hours
    can look back at the hours just before them. Every feature uses only
    earlier hours, so no future information leaks in.
    """
    usage = hourly["usage_kw"]
    hour = hourly.index.hour

    feats = pd.DataFrame(index=hourly.index)
    feats["usage_kw"] = usage                                   # the level itself
    feats["hour"] = hour                                        # hour of day (0-23)
    feats["diff_1h"] = usage - usage.shift(1)                   # change since last hour
    feats["diff_24h"] = usage - usage.shift(24)                 # change vs same hour yesterday
    feats["roll_24h_mean"] = usage.shift(1).rolling(24).mean()  # mean of the last 24 hours

    # How far from the typical value for this hour (learned from training months)?
    base_mean = baseline["mean"].reindex(hour).to_numpy()
    base_std = baseline["std"].reindex(hour).to_numpy()
    feats["dev_hour_baseline"] = (usage.to_numpy() - base_mean) / base_std

    # How far from the same hour over the previous 7 days? (adapts to the season)
    recent_same_hour = sum(usage.shift(24 * k) for k in range(1, 8)) / 7
    feats["dev_recent_same_hour"] = usage - recent_same_hour

    # Share of the load that is AC. clip() avoids dividing by ~0 at very low usage.
    feats["ac_share"] = (hourly["ac_kw"] / usage.clip(lower=0.05)).clip(0, 1)

    return feats.dropna()          # the first 7 days have no full history
