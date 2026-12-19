"""Step L3: explore the hourly data to decide which features are worth building.
Run from the project root:  python3 tools/explore.py
Saves charts in reports/ and prints a text summary."""
import pandas as pd
import matplotlib
matplotlib.use("Agg")                      # save images without opening a window
import matplotlib.pyplot as plt

hourly = pd.read_csv("data/house31_hourly.csv", index_col="datetime", parse_dates=True)
hourly["hour"] = hourly.index.hour
hourly["weekday"] = hourly.index.day_of_week          # Monday = 0 ... Sunday = 6
hourly["is_weekend"] = hourly["weekday"] >= 5
hourly["month"] = hourly.index.month
hourly["ac_share"] = hourly["ac_kw"] / hourly["usage_kw"]

# ---- 1. Text summary -------------------------------------------------------
print("Overall usage_kw summary:")
print(hourly["usage_kw"].describe().round(2))

print("\nAverage usage_kw by month (kW):")
print(hourly.groupby("month")["usage_kw"].mean().round(2))

print("\nAverage usage_kw by hour of day (kW):")
print(hourly.groupby("hour")["usage_kw"].mean().round(2))

print("\nWeekday vs weekend average (kW):")
print(hourly.groupby("is_weekend")["usage_kw"].mean().round(2))

print("\nAverage AC share of usage by month:")
print(hourly.groupby("month")["ac_share"].mean().round(2))

print("\nCorrelation between usage and its value 1 hour ago / 24 hours ago:")
print("lag 1h :", round(hourly["usage_kw"].corr(hourly["usage_kw"].shift(1)), 2))
print("lag 24h:", round(hourly["usage_kw"].corr(hourly["usage_kw"].shift(24)), 2))

# ---- 2. Charts -------------------------------------------------------------
# Chart 1: average day shape, July vs September
fig, ax = plt.subplots(figsize=(8, 4))
for m, label in [(7, "July"), (9, "September")]:
    prof = hourly[hourly["month"] == m].groupby("hour")["usage_kw"].mean()
    ax.plot(prof.index, prof.values, label=label)
ax.set_title("Average usage by hour of day: July vs September")
ax.set_xlabel("Hour of day"); ax.set_ylabel("Average power (kW)"); ax.legend()
fig.savefig("reports/explore_hour_july_vs_sept.png", dpi=120, bbox_inches="tight")

# Chart 2: weekday vs weekend
fig, ax = plt.subplots(figsize=(8, 4))
for flag, label in [(False, "Weekday"), (True, "Weekend")]:
    prof = hourly[hourly["is_weekend"] == flag].groupby("hour")["usage_kw"].mean()
    ax.plot(prof.index, prof.values, label=label)
ax.set_title("Average usage by hour of day: weekday vs weekend")
ax.set_xlabel("Hour of day"); ax.set_ylabel("Average power (kW)"); ax.legend()
fig.savefig("reports/explore_weekday_weekend.png", dpi=120, bbox_inches="tight")

# Chart 3: daily total energy
daily = hourly["usage_kw"].resample("D").sum()      # sum of 24 hourly kWh values
fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(daily.index, daily.values)
ax.set_title("Daily energy use (kWh per day)")
ax.set_xlabel("Date"); ax.set_ylabel("kWh per day")
fig.savefig("reports/explore_daily_totals.png", dpi=120, bbox_inches="tight")

print("\nSaved 3 charts in reports/")
