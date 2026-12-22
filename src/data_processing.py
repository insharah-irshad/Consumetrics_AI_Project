"""data_processing.py
Step L1: load and validate the raw House 31 data.
(Later steps will add hourly aggregation and the train/test split.)
"""
import pandas as pd

# Columns we expect in the raw LUMS REWD-P file for House 31
REQUIRED_COLUMNS = [
    "datetime",
    "Usage (kW)",
    "BR_1_AC (kW)",
    "BR_2_AC (kW)",
    "BR_3_AC (kW)",
    "Kitchen (kW)",
]


def load_raw(path):
    """Read the raw minute-level CSV and return a DataFrame indexed by time."""
    df = pd.read_csv(path)

    # 1. Make sure the columns we need are really there
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # 2. Convert text to real timestamps.
    #    format="mixed" is needed because the very first row is "2023-11-01"
    #    (no time part) while the other rows are "2023-11-01 00:01:00".
    df["datetime"] = pd.to_datetime(df["datetime"], format="mixed")

    # 3. Use the timestamp as the index (row label)
    return df.set_index("datetime")


def validate(df):
    """Check the data quality and return the results as a dictionary."""
    step = df.index.to_series().diff().dropna()
    usage_cols = [c for c in df.columns if "(kW)" in c]

    return {
        "rows": len(df),
        "start": df.index.min(),
        "end": df.index.max(),
        "is_sorted": bool(df.index.is_monotonic_increasing),
        "duplicate_timestamps": int(df.index.duplicated().sum()),
        "irregular_steps": int((step != pd.Timedelta(minutes=1)).sum()),
        "missing_values": int(df[usage_cols].isna().sum().sum()),
        "negative_values": int((df[usage_cols] < 0).sum().sum()),
    }


# ---------------------------------------------------------------------------
# Step L2: hourly data and the train/test split
# ---------------------------------------------------------------------------
AC_COLUMNS = ["BR_1_AC (kW)", "BR_2_AC (kW)", "BR_3_AC (kW)"]


def to_hourly(df, start="2024-05-01", end="2024-09-30"):
    """Select the analysis window and convert minute data to hourly data.

    The raw values are POWER (kW). The mean power over one hour is the same
    number as the energy used in that hour (kWh), so we use the mean.
    """
    window = df.loc[start:end]                 # both dates are included
    hourly = window.resample("h").mean()       # one row per hour

    return pd.DataFrame({
        "usage_kw": hourly["Usage (kW)"],
        # min_count=3 keeps the result empty (NaN) if any AC value is missing,
        # instead of silently treating it as 0
        "ac_kw": hourly[AC_COLUMNS].sum(axis=1, min_count=3),
        "kitchen_kw": hourly["Kitchen (kW)"],
    })


def split_train_test(hourly, train_end="2024-08-31", test_start="2024-09-01"):
    """Split in time order. No shuffling, so the future never leaks into training."""
    train = hourly.loc[:train_end]
    test = hourly.loc[test_start:]
    return train, test


def save_hourly(hourly, path):
    """Save the hourly data to a small CSV file."""
    hourly.to_csv(path)
