"""Manual check for Step L2. Run from the project root:
python3 tools/check_l2.py data/karachi_House31.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data_processing import (AC_COLUMNS, load_raw, save_hourly,
                             split_train_test, to_hourly)

raw = load_raw(sys.argv[1])
hourly = to_hourly(raw)

print("Hourly shape:", hourly.shape)
print("Columns:", list(hourly.columns))
print("From", hourly.index.min(), "to", hourly.index.max())
print("Missing hours:", int(hourly.isna().any(axis=1).sum()))
print(hourly.head(3))

train, test = split_train_test(hourly)
print("\nTrain:", train.shape, train.index.min(), "->", train.index.max())
print("Test: ", test.shape, test.index.min(), "->", test.index.max())

# Hand check: one hour computed directly from its 60 raw minutes
hour = "2024-07-15 14:00:00"
minutes = raw.loc[hour:"2024-07-15 14:59:00"]
print("\nHand check for", hour)
print("raw minutes used:", len(minutes))
print("usage  by hand:", round(minutes["Usage (kW)"].mean(), 6),
      "| in hourly:", round(hourly.loc[hour, "usage_kw"], 6))
print("ac     by hand:", round(minutes[AC_COLUMNS].sum(axis=1).mean(), 6),
      "| in hourly:", round(hourly.loc[hour, "ac_kw"], 6))

save_hourly(hourly, "data/house31_hourly.csv")
print("\nSaved data/house31_hourly.csv")
