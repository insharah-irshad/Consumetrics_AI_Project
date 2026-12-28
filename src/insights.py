"""insights.py
Step L7 (part 1): turn a flagged hour into plain FACTS and PATTERNS.
No AI service is used here, so this part always works offline.
"""
import pandas as pd

SAFETY_NOTE = ("This is a statistical anomaly, not a confirmed appliance fault "
               "or electricity theft.")


def _period(hour):
    if hour >= 22 or hour < 6:
        return "night"
    if hour < 12:
        return "morning"
    if hour < 17:
        return "afternoon"
    return "evening"


def build_facts(table, hourly, when):
    """Collect the facts about one flagged hour. `when` is a timestamp or string."""
    when = pd.Timestamp(when)
    row = table.loc[when]
    actual, usual = float(row["actual_kw"]), float(row["usual_kw"])
    usage = hourly["usage_kw"]

    def at(offset_hours):
        t = when - pd.Timedelta(hours=offset_hours)
        return float(usage.loc[t]) if t in usage.index else None

    ac_share = float(hourly.loc[when, "ac_kw"] / max(actual, 0.05))

    flagged = table["is_anomaly"]
    run = 1
    for step in (1, -1):
        t = when + pd.Timedelta(hours=step)
        while t in flagged.index and flagged.loc[t]:
            run += 1
            t += pd.Timedelta(hours=step)

    return {
        "time": when,
        "weekday": when.day_name(),
        "hour": when.hour,
        "period": _period(when.hour),
        "actual_kw": actual,
        "usual_kw": usual,
        "ratio": actual / usual if usual else None,
        "direction": "higher" if actual > usual else "lower",
        "previous_hour_kw": at(1),
        "same_hour_yesterday_kw": at(24),
        "ac_share": min(ac_share, 1.0),
        "score": float(row["score"]),
        "severity": row["severity"],
        "flagged_in_a_row": run,
    }


def detect_patterns(table):
    """Detect night-time clusters, repeated hours, consecutive anomalies,
    and weekend-versus-weekday differences.
    """
    if table is None or table.empty:
        return []

    working = table.copy()
    working.index = pd.to_datetime(working.index, errors="coerce")
    working = working[~working.index.isna()].sort_index()

    if working.empty or "is_anomaly" not in working.columns:
        return []

    flags = working["is_anomaly"].fillna(False).astype(bool)
    flagged = working.loc[flags]
    n = len(flagged)

    if n == 0:
        return []

    patterns = []

    above = int((flagged["actual_kw"] > flagged["usual_kw"]).sum())
    patterns.append(
        f"{n} unusual hours found: {above} higher than usual and "
        f"{n - above} lower than usual."
    )

    # Night-time activity: 10 PM to 6 AM
    night_mask = pd.Series(
        [_period(timestamp.hour) == "night" for timestamp in flagged.index],
        index=flagged.index
    )
    night_times = flagged.index[night_mask]
    night_count = len(night_times)

    if night_count:
        if night_count / n >= 0.5:
            patterns.append(
                f"{night_count} of {n} unusual hours occurred overnight "
                "(10 PM to 6 AM)."
            )

        night_run = 0
        longest_night_run = 0
        previous = None

        for timestamp in night_times:
            if previous is not None and timestamp - previous == pd.Timedelta(hours=1):
                night_run += 1
            else:
                night_run = 1

            longest_night_run = max(longest_night_run, night_run)
            previous = timestamp

        if longest_night_run >= 2:
            patterns.append(
                f"A night-time cluster of {longest_night_run} consecutive "
                "unusual hours was detected."
            )

    # Repeated clock hours
    counts = flagged.index.hour.value_counts().sort_index()
    for hour, count in counts[counts >= 2].items():
        patterns.append(
            f"Unusual readings repeated around {hour:02d}:00 "
            f"({count} times)."
        )

    # Multiple unusual readings on the same date
    per_day = flagged.groupby(flagged.index.date).size()
    for day, count in per_day[per_day >= 2].items():
        patterns.append(f"{count} unusual hours occurred on {day:%d %b}.")

    # Consecutive unusual hours; a missing timestamp breaks the sequence
    longest_run = 0
    current_run = 0
    previous_time = None

    for timestamp, is_flagged in flags.items():
        if is_flagged:
            if (
                previous_time is not None
                and timestamp - previous_time == pd.Timedelta(hours=1)
            ):
                current_run += 1
            else:
                current_run = 1

            longest_run = max(longest_run, current_run)
            previous_time = timestamp
        else:
            current_run = 0
            previous_time = None

    if longest_run >= 2:
        patterns.append(
            f"Up to {longest_run} unusual hours occurred consecutively."
        )

    # Weekend versus weekday: compare rates, not raw counts
    weekday_mask = working.index.dayofweek < 5
    weekend_mask = working.index.dayofweek >= 5

    weekday_total = int(weekday_mask.sum())
    weekend_total = int(weekend_mask.sum())

    weekday_anomalies = int(flags[weekday_mask].sum())
    weekend_anomalies = int(flags[weekend_mask].sum())

    if weekday_total and weekend_total:
        weekday_rate = weekday_anomalies / weekday_total * 100
        weekend_rate = weekend_anomalies / weekend_total * 100

        patterns.append(
            f"Weekday anomaly rate: {weekday_rate:.2f}% "
            f"({weekday_anomalies}/{weekday_total} hours); "
            f"weekend anomaly rate: {weekend_rate:.2f}% "
            f"({weekend_anomalies}/{weekend_total} hours)."
        )

        if weekend_rate > weekday_rate:
            patterns.append(
                "Unusual readings were proportionally more frequent "
                "during weekends in this test period."
            )
        elif weekday_rate > weekend_rate:
            patterns.append(
                "Unusual readings were proportionally more frequent "
                "on weekdays in this test period."
            )
        else:
            patterns.append(
                "Weekday and weekend anomaly rates were equal "
                "in this test period."
            )

    return patterns


def fallback_card(facts, patterns=None):
    """Plain-facts text, built by our code. Works with no internet."""
    f = facts
    ratio = f["ratio"]
    if ratio is None:
        size = ""
    elif f["direction"] == "higher":
        size = f" ({ratio:.1f}x the usual)"
    else:
        size = f" ({ratio * 100:.0f}% of the usual)"
    lines = [
        f"{f['time']:%a %d %b %Y, %H:%M} | Severity: {f['severity']}",
        f"What was detected: usage was {f['actual_kw']:.2f} kW, {f['direction']} "
        f"than the usual {f['usual_kw']:.2f} kW for this hour{size}.",
        f"Around it: previous hour {f['previous_hour_kw']:.2f} kW" if f["previous_hour_kw"] is not None else "",
        f"Same hour yesterday: {f['same_hour_yesterday_kw']:.2f} kW" if f["same_hour_yesterday_kw"] is not None else "",
        f"AC share of the load: {f['ac_share'] * 100:.0f}%.",
    ]
    lines = [x for x in lines if x]
    if f["flagged_in_a_row"] > 1:
        lines.append(f"This is part of {f['flagged_in_a_row']} unusual hours in a row.")
    lines.append(SAFETY_NOTE)
    return "\n".join(lines)


def explain(table, hourly, when):
    """Text for the insight card."""
    return fallback_card(build_facts(table, hourly, when))


def generate_recommendations(table, hourly):
    """Generate practical recommendations from observed consumption data."""
    if table is None or hourly is None:
        return ["Load a dataset and run anomaly analysis to receive recommendations."]

    flagged = table[table["is_anomaly"].astype(bool)]

    if flagged.empty:
        return [
            "No unusual consumption hours were flagged in this test period.",
            "Continue monitoring monthly usage to establish a reliable baseline.",
            "Compare future consumption with similar weekdays and operating hours."
        ]

    actions = []
    n = len(flagged)

    # Repeated unusual hours
    hour_counts = flagged.index.hour.value_counts()
    repeated = hour_counts[hour_counts >= 2]

    if not repeated.empty:
        peak_hour = int(repeated.index[0])
        actions.append(
            f"Review activities and appliance schedules around "
            f"{peak_hour:02d}:00. This hour has repeated unusual readings."
        )

    # Night-time consumption
    night_count = sum(_period(h) == "night" for h in flagged.index.hour)
    if night_count / n >= 0.5:
        actions.append(
            f"{night_count} of {n} unusual readings occurred overnight. "
            "Compare night-time usage with normal occupancy and appliance schedules."
        )

    # AC contribution
    if "ac_kw" in hourly.columns and "usage_kw" in hourly.columns:
        matched = hourly.reindex(flagged.index)
        valid = matched.dropna(subset=["ac_kw", "usage_kw"])

        if not valid.empty:
            shares = (
                valid["ac_kw"] / valid["usage_kw"].clip(lower=0.05)
            ).clip(0, 1)
            average_share = float(shares.mean())

            if average_share >= 0.60:
                actions.append(
                    f"AC contributed approximately {average_share * 100:.0f}% "
                    "of usage during flagged hours. Review AC schedules and "
                    "temperature settings where appropriate."
                )

    # Higher-than-usual readings
    higher = flagged[flagged["actual_kw"] > flagged["usual_kw"]]
    if len(higher) >= max(2, n // 2):
        actions.append(
            "Several flagged readings were above their usual levels. "
            "Compare these periods with appliance usage and occupancy records."
        )

    # Lower-than-usual readings
    lower = flagged[flagged["actual_kw"] < flagged["usual_kw"]]
    if len(lower) >= max(2, n // 2):
        actions.append(
            "Several flagged readings were below their usual levels. "
            "Check whether these periods match reduced activity or planned shutdowns."
        )

    if not actions:
        actions.append(
            "Review the flagged hours against appliance schedules and "
            "daily activities to understand the unusual changes."
        )

    actions.append(
        "Validate these observations against real usage records before "
        "making appliance or maintenance decisions."
    )

    return actions
