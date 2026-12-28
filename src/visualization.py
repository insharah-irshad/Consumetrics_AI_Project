"""Clean, consistent visualizations for Consumetrics."""
import matplotlib.pyplot as plt
import pandas as pd

COLOR_LINE = "#398FBA"
COLOR_ANOMALY = "#E47768"
COLOR_TEST_BAND = "#168C83"
COLOR_GRID = "#E9EFED"
COLOR_TEXT = "#344B58"


def polish(ax):
    ax.set_facecolor("#FFFFFF")
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.85)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#E2EAE6")
    ax.tick_params(axis="both", colors="#71838A", labelsize=9, length=0, pad=7)
    ax.xaxis.label.set_color(COLOR_TEXT)
    ax.yaxis.label.set_color(COLOR_TEXT)
    ax.title.set_color(COLOR_TEXT)
    ax.title.set_fontsize(13)
    ax.title.set_fontweight("bold")
    ax.set_title(ax.get_title(), pad=16)
    ax.margins(x=0.015)


def finish(fig, ax):
    polish(ax)
    fig.patch.set_facecolor("#FFFFFF")
    fig.tight_layout(pad=2.3)
    return fig


def plot_hourly_profile(hourly):
    profile = hourly["usage_kw"].groupby(hourly.index.hour).mean()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(profile.index, profile.values, color=COLOR_LINE,
            linewidth=2.5, marker="o", markersize=4)
    ax.fill_between(profile.index, profile.values, alpha=0.10,
                    color=COLOR_LINE)
    ax.set_title("Average Electricity Usage by Hour")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Average power (kW)")
    ax.set_xticks(range(0, 24, 2))
    return finish(fig, ax)


def plot_weekday_profile(hourly):
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    avg = hourly["usage_kw"].groupby(hourly.index.day_of_week).mean()
    avg = avg.reindex(range(7))
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(names, avg.values, color="#78B9B0", width=0.58)
    bars[avg.values.argmax()].set_color(COLOR_LINE)
    ax.set_title("Average Electricity Usage by Weekday")
    ax.set_xlabel("Day of week")
    ax.set_ylabel("Average power (kW)")
    return finish(fig, ax)


def plot_daily_totals(hourly):
    daily = hourly["usage_kw"].resample("D").sum()
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(daily.index, daily.values, color=COLOR_LINE, linewidth=2)
    ax.fill_between(daily.index, daily.values, alpha=0.10,
                    color=COLOR_LINE)
    ax.set_title("Daily Electricity Consumption")
    ax.set_xlabel("Date")
    ax.set_ylabel("Energy (kWh)")
    fig.autofmt_xdate()
    return finish(fig, ax)


def plot_consumption(hourly, anoms=None, test_start="2024-09-01"):
    if anoms is not None and "is_anomaly" in anoms.columns:
        flagged = anoms[anoms["is_anomaly"].astype(bool)]
        flagged_usage = hourly.loc[
            hourly.index.intersection(flagged.index), "usage_kw"
        ]
    else:
        flagged_usage = pd.Series(dtype=float)

    fig, ax = plt.subplots(figsize=(12, 4.4), dpi=105)
    start = pd.Timestamp(test_start)

    if hourly.index.min() < start <= hourly.index.max():
        ax.axvspan(start, hourly.index.max(), color=COLOR_TEST_BAND,
                   alpha=0.08, label="Test period")

    ax.plot(hourly.index, hourly["usage_kw"], color=COLOR_LINE,
            linewidth=1.15, alpha=0.95, label="Electricity usage",
            solid_capstyle="round", zorder=2)

    ax.scatter(flagged_usage.index, flagged_usage.values,
               color=COLOR_ANOMALY, edgecolors="#FFFFFF",
               linewidths=1.0, s=54, zorder=4, label="Detected anomaly")

    ax.set_title("Electricity Usage & Detected Anomalies")
    ax.set_xlabel("Date")
    ax.set_ylabel("Power (kW)")
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF",
              edgecolor="#E8EFEC", framealpha=0.96, fontsize=9,
              labelspacing=0.7, borderpad=0.8)
    fig.autofmt_xdate()
    return finish(fig, ax)


def plot_ac_share(hourly):
    daily_ac = hourly["ac_kw"].resample("D").sum()
    daily_total = hourly["usage_kw"].resample("D").sum()
    share = daily_ac / daily_total * 100

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(share.index, share.values, color=COLOR_LINE, linewidth=2)
    ax.fill_between(share.index, share.values, alpha=0.10,
                    color=COLOR_LINE)
    ax.set_title("Air Conditioning Share of Daily Usage")
    ax.set_xlabel("Date")
    ax.set_ylabel("AC share (%)")
    ax.set_ylim(0, 100)
    fig.autofmt_xdate()
    return finish(fig, ax)
