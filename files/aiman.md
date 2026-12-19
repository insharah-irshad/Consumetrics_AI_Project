# Aiman: Charts and the Anomalies / Patterns Tabs

**Branch:** `feature/charts`
**Files you own:** `src/visualization.py`, and the Anomalies and Patterns tab code in `src/gui.py`
**Full steps:** `STEPS.md`, section 7 (Steps A1 to A6)

You do **not** need to wait for the model or the real data. Use the dummy files and build against them. When Inshara finishes the real data, you only change the file path.

## 1. What you are building

Charts that a householder can read, and a table listing the unusual hours. Charts are plain functions: they take a DataFrame and return a Matplotlib `Figure`.

## 2. The data you build against

Run the dummy script first (see `STEPS.md` section 4). Then:

```python
import pandas as pd
hourly = pd.read_csv("data/dummy/dummy_hourly.csv", index_col="datetime", parse_dates=True)
anoms = pd.read_csv("data/dummy/dummy_anomalies.csv", index_col="datetime", parse_dates=True)
```

- `hourly`: columns `usage_kw`, `ac_kw`, `kitchen_kw`, hourly, May to Sept 2024.
- `anoms`: columns `score`, `is_anomaly`, `severity` (`Normal`, `Low`, `Medium`, `High`), September only.
- The dummy data is **fake**. It must never appear in the report.

## 3. Learn from this example, then write your own

```python
import matplotlib.pyplot as plt

def plot_hourly_profile(hourly):
    """Average usage for each hour of the day."""
    profile = hourly["usage_kw"].groupby(hourly.index.hour).mean()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(profile.index, profile.values)
    ax.set_title("Average usage by hour of day")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Average power (kW)")
    return fig          # return the figure, never plt.show()
```

Test it alone:

```python
fig = plot_hourly_profile(hourly)
fig.savefig("reports/test_profile.png")
```

Open the image and check it looks right.

## 4. Checklist

**Charts (`visualization.py`)**
- [ ] Setup done (`STEPS.md` section 3), dummy data created
- [ ] Practice: one simple line chart saved as an image
- [ ] `plot_hourly_profile(hourly)`
- [ ] `plot_daily_totals(hourly)` (daily kWh = sum of the hourly values)
- [ ] `plot_consumption(hourly, anoms)` (usage line, red dots where `is_anomaly` is True)
- [ ] `plot_ac_share(hourly)` (`ac_kw / usage_kw`)
- [ ] Every chart has a title, axis labels with units, readable dates
- [ ] Colours from `DESIGN.md` section 4
- [ ] Test each chart by saving an image

**Anomalies tab (GUI)**
- [ ] Learn `ttk.Treeview` with a small practice table
- [ ] Columns: date/time, actual kW, usual kW, score, severity
- [ ] Fill it only with rows where `is_anomaly` is True
- [ ] Show the severity word, plus a colour
- [ ] Click a row: call a function that shows its insight (placeholder text until Inshara delivers it)
- [ ] Embed one chart in Tkinter with `FigureCanvasTkAgg` (example in `STEPS.md` A4)

**Extra**
- [ ] Patterns tab with four charts in a 2x2 grid

**Finish**
- [ ] Push to `feature/charts`, open a Pull Request
- [ ] Switch to real data when Inshara announces it

## 5. Concepts to learn

1. Pandas `groupby` (by hour of day, by date)
2. Matplotlib figures and axes (`fig, ax = plt.subplots()`)
3. Why we return a `Figure` instead of calling `plt.show()`
4. Tkinter frames and `ttk.Treeview`
5. Embedding a Matplotlib figure in Tkinter

## 6. Viva questions you must answer

1. What does each chart show, and why did we choose those charts?
2. Why do the chart functions return a Figure?
3. How do you mark the anomalies on the chart?
4. How does the table get its data? Where does the "usual kW" come from?
5. Why does the table show severity as a word and a colour?
6. How does the GUI avoid containing ML code?

## 7. Ask for help when

- A chart looks wrong and you don't know why. Send the code and a screenshot.
- You don't understand a line. Ask before you commit it.

## 8. Progress notes

| Date | What I did | Problem / question |
|---|---|---|
| | | |

## 9. Git

```bash
git pull origin main
git checkout -b feature/charts
git add src/visualization.py src/gui.py
git commit -m "Describe your change"
git push origin feature/charts
```
