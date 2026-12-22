# Consumetrics Tasks

Tick a box (`[x]`) when a task is done. Put your name next to the task you are working on. Keep each task small enough to finish in one or two sittings.

**Roles (fill in):**
- Member 1: ________ (data and features)
- Member 2: ________ (model and evaluation)
- Member 3: ________ (GUI, insights and docs)

**Priority:** **MVP** = must have. **Extra** = only after the MVP works.

---

## Phase 0: Setup and planning

- [x] Choose project idea and get it approved (anomaly detection, not a rule-based calculator)
- [x] Download one Karachi household file (`karachi_House31.csv`)
- [x] Inspect the CSV: columns, units (kW power), gaps, seasonality
- [x] Write PRD.md and ARCHITECTURE.md
- [ ] Teammates read PRD.md, ARCHITECTURE.md and DECISIONS.md
- [ ] Create private GitHub repo `Consumetrics` and add both teammates as collaborators
- [ ] Each member clones the repo and sets up the virtual environment
- [ ] Create `.gitignore` (venv, `__pycache__`, `raw_data/`) and `requirements.txt`
- [ ] Confirm the May to September 2024 window with the teacher
- [ ] Fill in team roles above

## Phase 1: Data processing (Member 1) **MVP**

- [ ] Move the full CSV into `raw_data/` (not committed)
- [ ] `load_raw`: read CSV, parse `datetime` with `format='mixed'`
- [ ] `validate`: check columns, order, duplicates, date range, missing values
- [ ] `to_hourly`: select 2024-05-01 to 2024-09-30, aggregate to hourly mean kW
- [ ] Add `ac_kw` (sum of 3 AC circuits) and `kitchen_kw`
- [ ] `split_train_test`: train May to Aug, test Sept, no shuffling
- [ ] `save_hourly`: write the small trimmed file to `data/`
- [ ] Check 3 sample hours by hand against the raw minute data
- [ ] Explore the hourly data with plots (daily pattern, weekday vs weekend, July vs September)

## Phase 2: Features and model (Member 1 + Member 2) **MVP**

- [ ] Decide the final feature list after exploration
- [ ] `fit_baseline`: typical kW per hour-of-week from training data only
- [ ] `build_features`: hour, weekday, night flag, previous-hour change, same hour yesterday, rolling 24h mean, deviation from baseline, AC share
- [ ] Check that no feature uses holdout data
- [ ] `train`: fit Isolation Forest on training features (fixed `random_state`)
- [ ] Choose and justify `contamination`
- [ ] `score`: score September, add severity (Low, Medium, High)
- [ ] `save_model` and `load_model` with Joblib (model and baseline together)
- [ ] Inspect flagged hours and check they make sense
- [ ] Write 5 lines in your own words explaining how Isolation Forest works

## Phase 3: Evaluation (Member 2) **MVP**

- [ ] `inject_synthetic_anomalies`: spikes and drops at known hours in a copy of September
- [ ] Document how many anomalies, how big, and where
- [ ] `evaluate`: precision, recall, F1 against the synthetic labels
- [ ] Run with 2 or 3 different seeds and magnitudes to see how results change
- [ ] Write the limitations (no real labels, seasonal drift July to September)
- [ ] **Extra:** compare with Local Outlier Factor on the same synthetic test

## Phase 4: Charts (Member 3) **MVP**

- [ ] `plot_consumption` with anomalies marked in red
- [ ] `plot_hourly_profile` (average usage by hour of day)
- [ ] `plot_daily_totals`
- [ ] `plot_ac_share`
- [ ] Charts return `Figure` objects (no `plt.show()`)

## Phase 5: Insights (Member 3, with Member 2) **MVP**

- [ ] `build_facts`: observed kW, usual kW, AC share, score, severity
- [ ] `detect_patterns`: night-time cluster, repeated hour-of-day, consecutive high hours, weekend vs weekday (only those the data supports)
- [ ] Plain-facts fallback card
- [ ] Safety line on every card: statistical anomaly, not a confirmed fault or theft
- [ ] Decide the AI provider (see DECISIONS.md)
- [ ] `explain`: AI call with strict prompt, timeout and fallback
- [ ] Test with no internet or no key, and confirm the fallback appears
- [ ] Store the API key in an environment variable, never in the repo

## Phase 6: GUI (Member 3) **MVP**

- [ ] Main window with `ttk.Notebook`
- [ ] Data tab: load bundled data, browse option, validation summary
- [ ] Dashboard tab: summary cards and main chart
- [ ] Anomalies tab: table with date, actual kW, usual kW, score, severity
- [ ] Insights tab: card shown when a row is selected
- [ ] Background thread for loading, training, scoring and the AI call
- [ ] Error messages shown in dialogs, not crashes
- [ ] **Extra:** Patterns, Model and Evaluation tabs
- [ ] **Extra:** export results to CSV, image or PDF

## Phase 7: Documentation and submission

- [ ] README.md: what it is, how to install and run on Ubuntu, dataset credit (LUMS REWD-P)
- [ ] Project proposal (friend), using the PRD
- [ ] Final report: method, results, limitations, no accuracy claims on real data
- [ ] Presentation slides
- [ ] Viva preparation: each member can explain their module and the whole pipeline
- [ ] Test a fresh clone on a clean setup before the demo
- [ ] Prepare an offline demo plan in case the internet fails

## Phase 8: Extras (only if time allows)

- [ ] Local Outlier Factor comparison
- [ ] Usage forecasting with a second model, evaluated with MAE and RMSE
- [ ] Bill estimate (look up current tariffs first, label as "estimate only")
- [ ] Weather-aware features from the dataset's weather files

---

## Weekly check

| Week | Goal | Done? |
|---|---|---|
| 1 | Repo set up, data processing finished | |
| 2 | Features and Isolation Forest working in the terminal | |
| 3 | Synthetic evaluation and charts | |
| 4 | Insights and GUI MVP | |
| 5 | AI explanation, export, polish | |
| 6 | Documentation, slides, viva practice | |

Adjust the weeks to your real deadline.
