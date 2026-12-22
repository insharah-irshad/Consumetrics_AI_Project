# Consumetrics Architecture

This document describes the planned technical design of Consumetrics. It is a design document: function names and signatures are the proposed interface and may change during implementation. Update this file when they do.

See `PRD.md` for the product requirements.

## 1. Design principles

1. **Separation of concerns.** Data processing, features, ML, evaluation, charts, insights and GUI live in separate modules. The GUI contains no ML code.
2. **No future leakage.** Anything learned from data (baselines, scaling, the model) is fitted on training months only, then applied to the holdout month.
3. **Offline first.** The core app runs locally on Ubuntu with no internet. The optional AI explanation layer has a fallback.
4. **Honest claims.** The system detects statistically unusual hours. It never claims theft, faults or exact causes.
5. **Simple over clever.** No databases, servers or frameworks beyond the listed libraries.

## 2. System overview

```mermaid
flowchart TD
    A[House 31 CSV<br/>1-minute kW] --> B[data_processing.py<br/>load, validate, clean, hourly]
    B --> C[feature_engineering.py<br/>features from train-only baselines]
    C --> D[anomaly_model.py<br/>Isolation Forest train / score]
    D --> E[insights.py<br/>patterns + facts]
    E --> F{AI service<br/>available?}
    F -- yes --> G[Language model writes explanation]
    F -- no --> H[Plain facts card fallback]
    G --> I[gui.py]
    H --> I
    B --> J[visualization.py<br/>charts]
    D --> J
    J --> I
    C --> K[evaluation.py<br/>synthetic anomalies + metrics]
    D --> K
    K --> I
```

## 3. Data flow, step by step

1. **Load.** Read `karachi_House31.csv` (525,600 rows, 1-minute, kW) and parse `datetime` with `format='mixed'` (the first timestamp has no time part).
2. **Validate.** Check required columns, sorted order, duplicate timestamps, date range and missing values.
3. **Select window.** Keep 2024-05-01 to 2024-09-30.
4. **Aggregate to hourly.** `Usage (kW)` is power, so hourly energy in kWh equals the mean kW over that hour. Do not sum minute values without dividing by 60. Missing minutes make some hours NaN (the known gap is 19 to 20 April, outside the chosen window).
5. **Split by time.** Training: 2024-05-01 to 2024-08-31. Holdout: 2024-09-01 to 2024-09-30. No shuffling.
6. **Features.** Compute features. Any baseline (for example typical kW for each hour-of-week) is computed from the training split only.
7. **Train.** Fit Isolation Forest on training features. Save with Joblib.
8. **Score.** Score holdout features, convert scores to severity.
9. **Explain.** Compare each flagged hour with its baseline and AC/kitchen load, detect patterns, then produce the explanation.
10. **Evaluate.** Inject synthetic anomalies into a copy of the holdout and compute precision, recall and F1 on those known labels.

## 4. Data contracts

### Raw columns (minute level)

| Column | Meaning |
|---|---|
| `datetime` | Timestamp, 1-minute steps |
| `Usage (kW)` | Whole-house power |
| `BR_1_AC (kW)`, `BR_2_AC (kW)`, `BR_3_AC (kW)` | Bedroom AC circuits |
| `Kitchen (kW)` | Kitchen circuit |

### Hourly DataFrame (output of `data_processing.py`)

Index: `DatetimeIndex` (hourly, sorted, no duplicates).

| Column | Meaning |
|---|---|
| `usage_kw` | Mean whole-house kW for the hour (equals kWh for that hour) |
| `ac_kw` | Sum of the three AC circuit means |
| `kitchen_kw` | Mean kitchen kW |

### Feature DataFrame (output of `feature_engineering.py`)

Candidate features, confirmed after data exploration: hour of day, day of week, night flag, previous-hour change, same hour yesterday, rolling 24-hour mean, deviation from the training baseline for that hour-of-week, AC share of load. Remove any feature that is redundant or does not help.

### Anomaly result DataFrame (output of `anomaly_model.py`)

| Column | Meaning |
|---|---|
| `score` | Isolation Forest anomaly score (higher means more unusual, after sign conversion) |
| `is_anomaly` | Boolean flag |
| `severity` | `Low`, `Medium`, `High` |

Severity thresholds are based on score percentiles of the training data. The cut-offs are decided during implementation and documented here.

## 5. Module responsibilities

### `src/data_processing.py`

Loads, validates, cleans and aggregates data. No ML.

Proposed functions:
- `load_raw(path) -> DataFrame`
- `validate(df) -> dict` (report of columns, range, missing values)
- `to_hourly(df, start, end) -> DataFrame`
- `split_train_test(hourly, train_end) -> (train, test)`
- `save_hourly(df, path)`

### `src/feature_engineering.py`

Builds features. Fits baselines on training data only.

- `fit_baseline(train_hourly) -> Baseline` (typical kW per hour-of-week, plus spread)
- `build_features(hourly, baseline) -> DataFrame`

The `Baseline` object is saved with the model so that the same baseline is used at scoring time.

### `src/anomaly_model.py`

The only module that imports scikit-learn's model class for production scoring.

- `train(features_train) -> IsolationForest`
- `save_model(model, baseline, path)` / `load_model(path)`
- `score(model, features) -> DataFrame` (columns in section 4)

Key parameters: `n_estimators`, `contamination`, `random_state` (fixed for repeatable results). Choice of `contamination` is justified in the report, not copied from a tutorial.

### `src/evaluation.py`

- `inject_synthetic_anomalies(hourly, seed) -> (modified_hourly, labels)` (spikes and drops with known positions)
- `evaluate(model, baseline, modified_hourly, labels) -> dict` (precision, recall, F1)
- Optional: `compare_models(...)` with Local Outlier Factor on the same synthetic test.

Metrics are computed **only** where labels exist. Real holdout results are reported as scores and charts, never as accuracy.

### `src/visualization.py`

Functions that build and return Matplotlib `Figure` objects (they do not call `plt.show()`), so the GUI can embed them and the report exporter can save them.

- `plot_consumption(hourly, anomalies)`
- `plot_hourly_profile(hourly)`
- `plot_daily_totals(hourly)`
- `plot_ac_share(hourly)`

### `src/insights.py`

- `detect_patterns(anomalies, hourly) -> list[dict]` (night-time clusters, repeated hour-of-day, consecutive high hours, weekend vs weekday). Only patterns the data can support are implemented.
- `build_facts(row, baseline, hourly) -> dict` (observed kW, usual kW, AC share, score, severity, detected patterns)
- `explain(facts) -> str` (calls the AI service, or returns the fallback)

### `src/recommendations.py`

Holds the guidance and safety rules given to the AI service (what to suggest, what never to claim). It also supplies the plain-facts fallback text builder.

### `src/gui.py`

Tkinter only. `ttk.Notebook` tabs (Data, Dashboard, Patterns, Model, Anomalies, Evaluation, Insights and Report). It calls the functions above and embeds the `Figure` objects with `FigureCanvasTkAgg`. MVP tabs: Data, Dashboard, Anomalies, Insights and Report.

### `main.py`

Starts the app. Nothing else.

## 6. AI explanation layer

Isolation Forest outputs numbers, not sentences. The written explanation comes from a language model, fed with facts computed by our code.

1. `insights.build_facts` creates a small dictionary of numbers.
2. `explain` sends those facts with a system prompt that says: use only the given facts; say "possible"; never claim theft, meter fault, appliance fault or exact cause; never promise savings.
3. The reply is shown on the insight card.
4. On any failure (no internet, no key, timeout, bad reply), `explain` returns a plain-facts card built by our code.

**Provider (open decision):** Gemini API (needs internet and a key, free tier exists for some models, verify current limits) or Ollama (local, offline, needs RAM). The provider is hidden behind one function so it can be swapped without changing the rest of the app.

**Key handling:** read the API key from an environment variable such as `GEMINI_API_KEY`. Never write it in code or commit it.

**Privacy:** only aggregate numbers from a public dataset are sent.

## 7. GUI and backend interaction

- The GUI calls plain functions and passes DataFrames or file paths.
- Long operations (loading, training, scoring, AI call) run in a worker thread. The worker puts results into a queue, and the GUI polls it with `after()`. Tkinter widgets are only updated from the main thread.
- Errors are caught at the GUI boundary and shown in a message box. The backend raises clear exceptions with readable messages.

## 8. Model and evaluation design

- **Algorithm:** Isolation Forest (unsupervised). Points that are easy to isolate with random splits get a higher anomaly score.
- **Training:** hourly features, May to August 2024.
- **Holdout:** September 2024, scored by the trained model.
- **Real-data evaluation:** score distribution, flagged hours on charts, inspection of examples. No accuracy claimed.
- **Synthetic evaluation:** spikes and drops injected into a copy of September at known hours. Precision, recall and F1 computed against those labels. The injection method and magnitudes are documented in the report, because results depend on them.
- **Known limitation:** usage declines from July to September, so some flags may reflect cooling trend rather than unusual behaviour.

## 9. Repository layout

```
Consumetrics/
  raw_data/              full CSV (git-ignored)
  data/                  trimmed hourly file (committed)
  src/
    data_processing.py
    feature_engineering.py
    anomaly_model.py
    evaluation.py
    visualization.py
    insights.py
    recommendations.py
    gui.py
  models/                saved model + baseline (Joblib)
  reports/               exported results
  main.py
  requirements.txt
  README.md
  PRD.md
  ARCHITECTURE.md
```

## 10. Testing approach

Keep it small and practical:
- Run each module from the terminal before connecting it to the GUI.
- Check hourly output against the raw file for a few sample hours (mean of 60 minutes).
- Check that no training statistic uses holdout data.
- Fix `random_state` so results are repeatable.
- Test the AI fallback by running with no key or no internet.

## 11. Security and licensing

- Do not commit the full dataset, models containing sensitive data, or any API key.
- Cite LUMS REWD-P in the README and the app's About section, and check the dataset's usage terms.

## 12. Out of scope for the first version

Weather features, forecasting, bill estimation, multi-household support, real-time smart meter input and web or mobile deployment (see Future Work in the PRD). Forecasting and Local Outlier Factor comparison are optional extras after the MVP works.

## 13. Decisions to record

| Decision | Status |
|---|---|
| AI provider: Gemini or Ollama | Open |
| Final feature list | After data exploration |
| `contamination` and severity thresholds | After first model run |
| Include forecasting | Open |
| Window May to September 2024 | Confirm with teacher |
