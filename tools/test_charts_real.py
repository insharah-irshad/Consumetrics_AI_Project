import sys
sys.path.append("src")
import pandas as pd
from visualization import (plot_hourly_profile, plot_daily_totals,
                           plot_consumption, plot_ac_share)

hourly = pd.read_csv("data/house31_hourly.csv",
                     index_col="datetime", parse_dates=True)

# No real anomalies exist yet, so pass an empty table (no red dots).
no_anoms = pd.DataFrame({"is_anomaly": pd.Series(dtype=bool)},
                        index=pd.DatetimeIndex([], name="datetime"))

plot_hourly_profile(hourly).savefig("reports/real_hourly_profile.png")
plot_daily_totals(hourly).savefig("reports/real_daily_totals.png")
plot_consumption(hourly, no_anoms).savefig("reports/real_consumption.png")
plot_ac_share(hourly).savefig("reports/real_ac_share.png")
print("Saved 4 REAL-data charts")
