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
    """Look for simple patterns across ALL flagged hours. Returns a list of strings."""
    flagged = table[table["is_anomaly"]]
    n = len(flagged)
    if n == 0:
        return []

    patterns = []
    above = int((flagged["actual_kw"] > flagged["usual_kw"]).sum())
    patterns.append(f"{n} unusual hours found: {above} higher than usual and "
                    f"{n - above} lower than usual.")

    night = int(sum(_period(h) == "night" for h in flagged.index.hour))
    if n >= 4 and night / n >= 0.5:
        patterns.append(f"{night} of {n} unusual hours fall at night (10 PM to 6 AM), "
                        "which is only a third of the day.")

    counts = flagged.index.hour.value_counts()
    for hour, c in counts[counts >= 2].sort_index().items():
        patterns.append(f"Unusual hours repeat around {hour:02d}:00 ({c} times).")

    per_day = flagged.groupby(flagged.index.date).size()
    for day, c in per_day[per_day >= 2].items():
        patterns.append(f"{c} unusual hours on {day:%d %b}.")

    is_flag = table["is_anomaly"]
    longest = (is_flag != is_flag.shift()).cumsum()[is_flag].value_counts()
    if len(longest) and longest.max() >= 2:
        patterns.append(f"Up to {int(longest.max())} unusual hours in a row.")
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
