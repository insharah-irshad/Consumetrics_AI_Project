"""Chart functions for Consumetrics.
Every function takes a DataFrame and RETURNS a matplotlib Figure.
Never call plt.show() here: the GUI will embed the figure."""
import matplotlib.pyplot as plt

# Colours from DESIGN.md section 4
COLOR_LINE = "#4A6FA5"
COLOR_ANOMALY = "#D64545"


def plot_hourly_profile(hourly):
    """Average usage for each hour of the day."""
    profile = hourly["usage_kw"].groupby(hourly.index.hour).mean()

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(profile.index, profile.values, color=COLOR_LINE)
    ax.set_title("Average usage by hour of day")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Average power (kW)")
    ax.set_xticks(range(0, 24, 2))
    ax.grid(True, linewidth=0.5, alpha=0.5)
    return fig


def plot_daily_totals(hourly):
    """Total energy (kWh) for each day."""
    daily = hourly["usage_kw"].resample("D").sum()

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(daily.index, daily.values, color=COLOR_LINE)
    ax.set_title("Daily energy use")
    ax.set_xlabel("Date")
    ax.set_ylabel("Energy (kWh)")
    ax.grid(True, linewidth=0.5, alpha=0.5)
    fig.autofmt_xdate()
    return fig


def plot_consumption(hourly, anoms):
    """Usage over time, with unusual hours marked as red dots."""
    flagged = anoms[anoms["is_anomaly"]]
    flagged_usage = hourly.loc[flagged.index, "usage_kw"]

    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.plot(hourly.index, hourly["usage_kw"], color=COLOR_LINE,
            linewidth=0.8, label="Usage")
    ax.scatter(flagged_usage.index, flagged_usage.values,
               color=COLOR_ANOMALY, s=25, zorder=3, label="Unusual hour")
    ax.set_title("Electricity usage over time")
    ax.set_xlabel("Date")
    ax.set_ylabel("Power (kW)")
    ax.grid(True, linewidth=0.5, alpha=0.5)
    ax.legend()
    fig.autofmt_xdate()
    return fig


def plot_ac_share(hourly):
    """Share of daily energy used by the three AC circuits (percent)."""
    daily_ac = hourly["ac_kw"].resample("D").sum()
    daily_total = hourly["usage_kw"].resample("D").sum()
    share = daily_ac / daily_total * 100

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(share.index, share.values, color=COLOR_LINE)
    ax.set_title("AC share of daily electricity use")
    ax.set_xlabel("Date")
    ax.set_ylabel("AC share of usage (%)")
    ax.set_ylim(0, 100)
    ax.grid(True, linewidth=0.5, alpha=0.5)
    fig.autofmt_xdate()
    return fig
