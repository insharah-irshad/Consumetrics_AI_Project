# Consumetrics: Final Report

**AI-Based Residential Electricity Consumption Anomaly Detection and Behavioral Analysis System**
Programming for AI Lab, BS Artificial Intelligence, Hamdard University

> **Status: draft skeleton.** Sections marked **[FILL]** need real numbers from the finished pipeline. Do not paste numbers from the dummy data (`data/dummy/`); it is fake.

## 1. Introduction
Household electricity tools mostly show totals and bills. Consumetrics instead learns one household's normal pattern and flags hours that are statistically unusual compared with it, then explains them in plain language. See `PRD.md` for the requirements.

## 2. Dataset
- Source: LUMS REWD-P, House 31 (Karachi). Credit LUMS and check its usage terms.
- 525,600 one-minute readings in kW (power, not cumulative energy), 1 Nov 2023 to 30 Oct 2024.
- One known gap of 300 values on 19 to 20 April 2024, outside the chosen window.
- Chosen window May to September 2024. Monthly usage ranges from about 307 kWh in winter to about 1,642 kWh in July, and the three AC circuits are about half of the load. Training on winter and testing on spring would flag normal seasonal change, so a single hot season was used (DECISIONS D5).

## 3. Method
### 3.1 Preprocessing
Minute readings were aggregated to hourly mean kW, which equals kWh for that hour. `ac_kw` is the sum of the three AC circuits and `kitchen_kw` the kitchen mean. **[FILL: three sample hours checked by hand against raw minutes.]**

### 3.2 Split and leakage control
Chronological split: training May to August 2024, test September 2024, no shuffling. All baselines (typical kW per hour-of-week) are computed from training months only.

### 3.3 Features
**[FILL: final feature list after data exploration, and which candidates were dropped and why.]**

### 3.4 Model
Isolation Forest (scikit-learn). Points that are easy to isolate with random splits receive a higher anomaly score. Parameters: `n_estimators` **[FILL]**, `contamination` **[FILL + justification]**, `random_state = 42`. Severity thresholds **[FILL: percentile cut-offs of training scores]**.

### 3.5 Explanations
Our code computes facts (observed kW, usual kW, AC share, score, patterns). A language model only phrases them, under strict rules: use only the given facts, say "possible", never claim theft or faults, never promise savings. If the service fails, a plain-facts card is shown. Provider chosen: **[FILL: Gemini or Ollama, and why]**.

### 3.6 Application
Tkinter app with a notebook of tabs, summary cards and an embedded Matplotlib chart. The GUI contains no ML code. Loading, training and scoring run in a background thread and report back through a queue, so the window stays responsive.

## 4. Evaluation
### 4.1 Real September data
Score distribution, flagged hours on charts and inspection of examples. **[FILL: number of flagged hours, severity counts, observations.]** No accuracy is claimed, because there are no verified labels.

### 4.2 Synthetic test
Known spikes and drops were injected into a copy of September. **[FILL: how many, how large, where, seeds used.]**

| Seed / magnitude | Precision | Recall | F1 |
|---|---|---|---|
| **[FILL]** | | | |

These metrics describe performance on injected anomalies only and depend on how they were created. They are not accuracy on real anomalies.

## 5. Results and discussion
**[FILL: what the model flagged, patterns found (night-time, repeated hours, weekday vs weekend), examples of insight cards.]**

## 6. Limitations
1. No verified labels exist, so real-world accuracy is unknown.
2. One household and one period. Results do not generalise to other homes.
3. Usage declines from about 1,500 kWh in July to about 1,000 kWh in September, so some flags may reflect the cooling trend.
4. Synthetic results depend on how the anomalies were generated.
5. The system cannot identify the cause of an anomaly and never confirms theft, meter faults or appliance faults.
6. Explanation text depends on an external language model, with a fallback when unavailable.

## 7. Future work
Weather features, usage forecasting (MAE and RMSE), bill estimate from current tariffs (labelled "estimate only"), Local Outlier Factor comparison, multi-household support.

## 8. Team contributions
See `reports/module_summaries.md`.

## 9. References
- LUMS REWD-P dataset (Lahore University of Management Sciences).
- Liu, Ting and Zhou (2008), Isolation Forest, IEEE ICDM.
- scikit-learn documentation, `IsolationForest`.
