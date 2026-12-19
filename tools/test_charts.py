import sys
sys.path.append("src")
import pandas as pd
from visualization import (plot_hourly_profile, plot_daily_totals,
                           plot_consumption, plot_ac_share)

hourly = pd.read_csv("data/dummy/dummy_hourly.csv",
                     index_col="datetime", parse_dates=True)
anoms = pd.read_csv("data/dummy/dummy_anomalies.csv",
                    index_col="datetime", parse_dates=True)

plot_hourly_profile(hourly).savefig("reports/test_hourly_profile.png")
plot_daily_totals(hourly).savefig("reports/test_daily_totals.png")
plot_consumption(hourly, anoms).savefig("reports/test_consumption.png")
plot_ac_share(hourly).savefig("reports/test_ac_share.png")
print("Saved 4 charts")
