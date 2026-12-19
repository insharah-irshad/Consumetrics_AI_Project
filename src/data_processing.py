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
