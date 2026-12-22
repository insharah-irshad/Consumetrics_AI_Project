# Consumetrics: Full Project Steps

Read this file first. It explains the whole project in order, who does what, and how all three of you can start on day one without waiting for each other.

Also read: `PRD.md` (what we are building), `ARCHITECTURE.md` (how it is built), `DESIGN.md` (how it looks), `DECISIONS.md` (why we chose things), `TASKS.md` (checklist).

## 1. The project in 5 lines

1. Real data: one Karachi house (House 31), one reading per minute, in kW.
2. We turn it into hourly data for May to September 2024.
3. Isolation Forest learns the house's normal pattern from May to August, then scores September to find unusual hours.
4. We prove the method with fake anomalies we inject ourselves (synthetic test), because real labels don't exist.
5. A Tkinter app shows graphs, the unusual hours, and a plain-language explanation for each.

## 2. Team split

> Write the real names in the Lead line. The split is based on your skills: the Lead builds the hard connected parts, the other two build well-defined parts with clear inputs and outputs.

| Person | Owns | Files |
|---|---|---|
| **Lead (name: ________)** | Data processing, features, Isolation Forest, synthetic evaluation, insights and AI explanation | `data_processing.py`, `feature_engineering.py`, `anomaly_model.py`, `evaluation.py`, `insights.py`, `recommendations.py` |
| **Aiman** | All charts, plus the Anomalies and Patterns tabs | `visualization.py`, parts of `gui.py` |
| **Ashweena** | Main window, Data and Dashboard tabs, README, proposal, report, slides | `main.py`, parts of `gui.py`, `README.md`, `reports/` |

Rule for everyone: **you must be able to explain your own code in the viva.** If you don't understand a line, ask before you commit it.

## 3. Setup (everyone, do this first)

### 3.1 Install tools (Ubuntu terminal)

```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-tk
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

`python3-tk` is needed for Tkinter.

### 3.2 Get the repo

The Lead creates the private GitHub repo `Consumetrics` and adds the others as collaborators (Settings, Collaborators). The others accept the email invitation. Then everyone:

```bash
git clone https://github.com/OWNER_USERNAME/Consumetrics.git
cd Consumetrics
python3 -m venv venv
source venv/bin/activate
pip install pandas numpy scikit-learn matplotlib joblib
```

Run `source venv/bin/activate` every time you open a new terminal.

### 3.3 Folder structure

```bash
mkdir -p raw_data data/dummy src models reports tools
```

### 3.4 Check Tkinter works

```bash
python3 -c "import tkinter; print('Tkinter OK')"
```

### 3.5 Where the real data lives

Only the Lead needs the big file. It goes in `raw_data/karachi_House31.csv` and is **never committed** (it is in `.gitignore`).

## 4. Start together: fake data (so nobody waits)

The Lead needs a few days to produce real data. Meanwhile Aiman and Ashweena build against **fake data with exactly the same columns** as the real pipeline will produce. When the real data is ready, they only change the file path.

Save this as `tools/make_dummy_data.py` and run it from the project root:

```python
"""Creates FAKE hourly data and FAKE anomaly results so teammates can build
charts and the GUI before the real pipeline exists.
Never use these files in the report or the demo results."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
idx = pd.date_range("2024-05-01", "2024-09-30 23:00", freq="h", name="datetime")
hour = idx.hour.values

usage = np.clip(2.5 + 1.2 * np.sin((hour - 14) / 24 * 2 * np.pi)
                + rng.normal(0, 0.3, len(idx)), 0.3, None)
hourly = pd.DataFrame({
    "usage_kw": usage,
    "ac_kw": usage * 0.5,
    "kitchen_kw": 0.2 + rng.random(len(idx)) * 0.1,
}, index=idx)

test = hourly.loc["2024-09-01":].copy()
pick = rng.choice(len(test), 15, replace=False)
test.iloc[pick, 0] *= 2.2          # make 15 fake spikes in usage_kw
hourly.loc[test.index, "usage_kw"] = test["usage_kw"]

score = rng.uniform(0.0, 0.3, len(test))
score[pick] = rng.uniform(0.55, 0.8, len(pick))
result = pd.DataFrame({"score": score}, index=test.index)
result["is_anomaly"] = result["score"] > 0.5
result["severity"] = pd.cut(result["score"], [-1, 0.5, 0.6, 0.7, 2],
                            labels=["Normal", "Low", "Medium", "High"]).astype(str)

hourly.to_csv("data/dummy/dummy_hourly.csv")
result.to_csv("data/dummy/dummy_anomalies.csv")
print(hourly.shape, result.shape, result["is_anomaly"].sum())
```

```bash
python3 tools/make_dummy_data.py
```

Expected output: `(3672, 3) (720, 3) 15`.

### The two data formats everyone builds against

**Hourly data** (`dummy_hourly.csv`): index `datetime` (hourly), columns `usage_kw`, `ac_kw`, `kitchen_kw`. Covers 1 May to 30 Sept 2024.

**Anomaly results** (`dummy_anomalies.csv`): index `datetime` (September only), columns `score`, `is_anomaly` (True/False), `severity` (`Normal`, `Low`, `Medium`, `High`).

Load them in Python like this:

```python
import pandas as pd
hourly = pd.read_csv("data/dummy/dummy_hourly.csv", index_col="datetime", parse_dates=True)
anoms = pd.read_csv("data/dummy/dummy_anomalies.csv", index_col="datetime", parse_dates=True)
```

If the Lead changes these formats, he or she must update this section and tell the others.

## 5. Git rules (everyone)

```bash
git pull origin main                    # always first
git checkout -b feature/yourpart        # once, your own branch
# ...work...
git add <your files>
git commit -m "Short clear message"
git push origin feature/yourpart
```

Then open a Pull Request on GitHub. The Lead reviews and merges. Commit small and often. Never commit `raw_data/`, `venv/` or any API key.

Branch names: `feature/data-model` (Lead), `feature/charts` (Aiman), `feature/gui` (Ashweena).

## 6. The Lead's steps

### Step L1: Load and validate the raw data (`data_processing.py`)
- `load_raw(path)`: read the CSV, parse `datetime` with `pd.to_datetime(..., format='mixed')` because the first timestamp has no time.
- `validate(df)`: check columns, sorted order, duplicates, date range, missing values.
- **Done when:** it prints 525,600 rows from 2023-11-01 to 2024-10-30.

### Step L2: Hourly data
- `to_hourly(df, start, end)`: select 2024-05-01 to 2024-09-30 and use `resample('h').mean()`.
- Create `ac_kw` (sum of the three AC columns) and `kitchen_kw`. Rename `Usage (kW)` to `usage_kw`.
- `split_train_test`: train May to Aug, test Sept, no shuffling.
- `save_hourly`: save the small file to `data/`.
- **Done when:** the output has the same column names as `dummy_hourly.csv`, and 3 sample hours match the average of their 60 raw minutes.
- **Tell the team** so they can switch from dummy to real data.

### Step L3: Explore
Plot the average usage by hour of day, weekday vs weekend, and July vs September. This decides your features.

### Step L4: Features (`feature_engineering.py`)
- `fit_baseline(train)`: typical kW per hour-of-week from **training data only**.
- `build_features(hourly, baseline)`: hour, weekday, night flag, previous-hour change, same hour yesterday, rolling 24h mean, deviation from baseline, AC share.
- **Done when:** you can show that no feature uses September data when computing training statistics.

### Step L5: Model (`anomaly_model.py`)
- `train(features_train)`: `IsolationForest(n_estimators=..., contamination=..., random_state=42)`.
- `score(model, features)`: returns a DataFrame with `score`, `is_anomaly`, `severity` in the same format as `dummy_anomalies.csv`. Be careful with the sign of scikit-learn's scores and document your choice.
- Save and load with Joblib (model and baseline together).
- **Done when:** the output file matches the dummy format. Tell the team.

### Step L6: Synthetic evaluation (`evaluation.py`)
- `inject_synthetic_anomalies`: spikes and drops at known hours in a copy of September.
- `evaluate`: precision, recall, F1 against those known labels.
- Try 2 or 3 seeds and sizes and write down how results change.
- Write the limitations. Never call any number "accuracy on real anomalies".

### Step L7: Insights and AI explanation (`insights.py`, `recommendations.py`)
- `build_facts`: observed kW, usual kW, AC share, score, severity.
- `detect_patterns`: night cluster, repeated hour, consecutive high hours, weekend vs weekday (only those the data supports).
- Plain-facts fallback card first.
- Then `explain`: send only the facts to the language model with a strict prompt, with a timeout. On any error use the fallback. Provider (Gemini or Ollama) is open in `DECISIONS.md` D11.
- Key in an environment variable only.

### Step L8: Integrate and review
- Review Pull Requests from Aiman and Ashweena.
- Switch the GUI from dummy data to real data.
- Run the full app on a fresh clone.

## 7. Aiman's steps (charts and Anomalies/Patterns tabs)

Start now, using the dummy data. You do not need the real pipeline.

### Step A1: Learn Matplotlib basics
Make a simple line chart from `dummy_hourly.csv` with a title, axis labels and units. Save it as an image to check it.

### Step A2: Write the chart functions (`visualization.py`)
Each function takes a DataFrame and **returns a Matplotlib `Figure`** (use `fig, ax = plt.subplots()` and `return fig`). Never call `plt.show()` inside them.

- `plot_consumption(hourly, anomalies)`: usage line, anomalies as red dots (`is_anomaly == True`).
- `plot_hourly_profile(hourly)`: average `usage_kw` by hour of day.
- `plot_daily_totals(hourly)`: daily total kWh (sum of hourly values).
- `plot_ac_share(hourly)`: AC share of total usage over time.
- Follow the colours and chart rules in `DESIGN.md`, sections 4 and 5.

### Step A3: Test charts alone
Write a tiny test script that calls each function and saves the figure with `fig.savefig("reports/test_x.png")`. Look at the pictures.

### Step A4: Embed a chart in Tkinter (learning step)
```python
import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from visualization import plot_hourly_profile
# build root, make fig = plot_hourly_profile(hourly)
canvas = FigureCanvasTkAgg(fig, master=frame)
canvas.draw()
canvas.get_tk_widget().pack(fill="both", expand=True)
```

### Step A5: Anomalies tab
Use `ttk.Treeview` with columns: date/time, actual kW, usual kW, score, severity. Fill it from the anomaly DataFrame (only rows where `is_anomaly` is True). Colour the severity cell and always show the word too. Selecting a row should call a function that shows the insight (the Lead provides it later). Until then, show a placeholder.

### Step A6 (extra): Patterns tab
Four charts in a 2x2 grid using your existing functions.

## 8. Ashweena's steps (main window, Data/Dashboard tabs, documents)

Start now, using the dummy data.

### Step S1: Learn Tkinter basics
Make a small window with a label, a button and an entry. Learn `ttk.Notebook` (tabs) and `ttk.Treeview`.

### Step S2: Main window (`main.py`, `gui.py`)
- Window 1200 x 750, title "Consumetrics: Electricity Usage Analysis".
- `ttk.Notebook` with tabs: Data, Dashboard, Anomalies, Insights and Report.
- A status bar at the bottom with a text label and a progress bar.
- Follow `DESIGN.md` sections 2 to 4.

### Step S3: Data tab
- Show which dataset is loaded.
- A "Browse other CSV" button using `tkinter.filedialog`.
- A validation summary (rows, date range, missing values). Show dummy text until the Lead's `validate` exists.
- A "Run preprocessing" button (disabled until the file is valid).

### Step S4: Dashboard tab
- Four summary cards: total kWh, average kW, peak hour, anomaly count. Calculate them from the DataFrames.
- The main chart: use Aiman's `plot_consumption` once it exists.
- "Train model" and "Analyze test month" buttons, disabled until their previous step is done.

### Step S5: Slow tasks without freezing
Learn the pattern: run the slow function in a `threading.Thread`, put the result in a `queue.Queue`, and check the queue with `root.after(100, check)`. Only the main thread updates widgets. This matters because training and the AI call take time.

### Step S6: Error handling
Wrap backend calls in `try/except` and show `messagebox.showerror` with a readable sentence. No Python traceback shown to the user.

### Step S7: Documents
- `README.md`: what the project is, install commands from section 3, how to run (`python3 main.py`), dataset credit (LUMS REWD-P).
- Proposal, report and slides, using the PRD. Collect a short summary from each teammate about their own module.

## 9. Integration points (who gives what to whom)

| From | To | What | When |
|---|---|---|---|
| Lead | Everyone | Dummy data script and the two formats (section 4) | Day 1 |
| Lead | Aiman, Ashweena | Real `hourly` data | After Step L2 |
| Lead | Aiman, Ashweena | Real `anomalies` DataFrame | After Step L5 |
| Lead | Ashweena, Aiman | Insight card function (`explain`, `build_facts`) | After Step L7 |
| Aiman | Ashweena | Chart functions returning Figures | After Step A2 |
| Ashweena | Everyone | Main window with tabs to plug into | After Step S2 |

## 10. Suggested order and timing

Adjust to your real deadline.

| Stage | Lead | Aiman | Ashweena |
|---|---|---|---|
| 1 | Setup, repo, dummy data (L-setup), Step L1 | Setup, Step A1 | Setup, Step S1 |
| 2 | Steps L2 and L3 | Step A2 and A3 | Step S2 |
| 3 | Steps L4 and L5 | Step A4 and A5 | Steps S3 and S4 |
| 4 | Step L6 | Step A5 finish, A6 extra | Step S5 and S6 |
| 5 | Step L7 | Help with integration and testing | Step S7 start, integration |
| 6 | Step L8 | Testing, slides | README, report, slides, viva practice |

## 11. Definition of done (before the demo)

- [ ] App opens with the real data, no errors
- [ ] Isolation Forest trained on May to Aug, September scored
- [ ] Synthetic test results written with limitations
- [ ] Charts and Anomalies table work
- [ ] Insight card shows the safety note, and the fallback works with no internet
- [ ] No API key, big dataset or `venv/` in the repo
- [ ] README lets a stranger run it on Ubuntu from a fresh clone
- [ ] Each member can explain their own module and the whole pipeline
- [ ] Nobody claims accuracy on real anomalies, theft detection or fault diagnosis

## 12. Honest-claims rules (important for the viva)

1. We detect **statistically unusual hours**, not faults or theft.
2. Precision, recall and F1 exist **only for the synthetic test**.
3. Results are for one house and one period only.
4. The dummy data is fake and must never appear in results.
5. The language model only phrases the result. Detection and features are ours.

## 13. If someone is stuck

1. Read the error message from the bottom up.
2. Try the smallest piece alone (one function, one chart).
3. Ask the team with the exact error and the code.
4. Ask the AI mentor, and ask it to **explain**, not just give code.
