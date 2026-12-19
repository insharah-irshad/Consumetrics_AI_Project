# Inshara: Lead Developer (Data, Features, Model, Evaluation, Insights)

**Branch:** `feature/data-model`
**Modules you own:** `data_processing.py`, `feature_engineering.py`, `anomaly_model.py`, `evaluation.py`, `insights.py`, `recommendations.py`
**Full steps:** `STEPS.md`, section 6 (Steps L1 to L8)

You build the connected, hard parts. If the data or the model is wrong, everything else is wrong, so you work first and the others build against the dummy data until you deliver.

## 1. Facts about the data (verified)

- `karachi_House31.csv`: 525,600 one-minute rows, 2023-11-01 to 2024-10-30.
- Columns: `datetime`, `Usage (kW)`, `BR_1_AC (kW)`, `BR_2_AC (kW)`, `BR_3_AC (kW)`, `Kitchen (kW)`.
- Values are **power in kW**. Hourly energy (kWh) = mean kW over the hour.
- First timestamp has no time part: parse with `format='mixed'`.
- Only gap: 19 to 20 April 2024, outside our window.
- Window: 2024-05-01 to 2024-09-30. Train May to Aug, test Sept.
- Winter use is about 300 kWh/month, July about 1,640. AC is about half of all usage.

## 2. Deliverables and formats you must produce

| Deliverable | Format |
|---|---|
| Hourly data | index `datetime`, columns `usage_kw`, `ac_kw`, `kitchen_kw` (same as `dummy_hourly.csv`) |
| Anomaly results | index `datetime`, columns `score`, `is_anomaly`, `severity` (same as `dummy_anomalies.csv`) |
| Saved model + baseline | Joblib file in `models/` |
| Synthetic test results | table of precision, recall, F1 in `reports/` |
| Insight functions | `build_facts`, `detect_patterns`, `explain` (with fallback) |

Aiman and Ashweena depend on these two formats. If you change them, update `STEPS.md` and tell them.

## 3. Checklist

**Setup**
- [ ] Create the private GitHub repo and add Aiman and Ashweena as collaborators
- [ ] Add `.gitignore` (`venv/`, `__pycache__/`, `raw_data/`) and `requirements.txt`
- [ ] Save and run `tools/make_dummy_data.py`, push it so the others can pull
- [ ] Put the big CSV in `raw_data/`

**Data (L1 to L3)**
- [ ] `load_raw`, `validate`
- [ ] `to_hourly` (resample mean), `ac_kw`, `kitchen_kw`, `split_train_test`, `save_hourly`
- [ ] Hand-check 3 sample hours against 60 raw minutes each
- [ ] Tell the team the real hourly data is ready
- [ ] Explore: hour of day, weekday vs weekend, July vs September

**Features and model (L4, L5)**
- [ ] `fit_baseline` from training data only
- [ ] `build_features`
- [ ] Prove no feature uses holdout data
- [ ] `train`, choose and justify `contamination`
- [ ] `score` with severity thresholds from training score percentiles
- [ ] Save and load model plus baseline together
- [ ] Output matches `dummy_anomalies.csv` format, then tell the team

**Evaluation (L6)**
- [ ] `inject_synthetic_anomalies`, `evaluate`
- [ ] Try 2 or 3 seeds and sizes, record the results
- [ ] Write limitations
- [ ] Extra: Local Outlier Factor comparison

**Insights (L7)**
- [ ] `build_facts`, `detect_patterns`
- [ ] Plain-facts fallback
- [ ] Decide Gemini vs Ollama (`DECISIONS.md` D11), then `explain` with strict prompt and timeout
- [ ] API key only in an environment variable

**Team (L8)**
- [ ] Review Pull Requests from Aiman and Ashweena
- [ ] Switch the GUI from dummy to real data
- [ ] Test from a fresh clone

## 4. Concepts to learn

1. Pandas `resample`, power vs energy
2. Time-based splitting and data leakage
3. Feature engineering for time series (lags, rolling windows)
4. Isolation Forest: random splits isolate unusual points faster. Know `n_estimators`, `contamination`, `random_state`
5. Score sign in scikit-learn (`score_samples` and `decision_function` are higher for normal points)
6. Precision, recall, F1 and why accuracy misleads when anomalies are rare
7. Prompt design: facts only, no invented causes, fallback on failure

## 5. Viva questions you must answer

1. Why hourly and not minute data? How did you know the values are kW?
2. Why May to September? What happens with winter data?
3. What is data leakage? How did you prevent it?
4. Explain each feature. Is any redundant?
5. How does Isolation Forest work? Why unsupervised?
6. How did you choose `contamination` and the severity levels?
7. How do you know it works without real labels?
8. How were synthetic anomalies created? Could that make the result too easy?
9. Why no accuracy number for the real September data?
10. What does the language model do, and what is yours?
11. What if there is no internet?

## 6. Progress notes

| Date | What I did | Problem / question |
|---|---|---|
| | | |

## 7. Git

```bash
git pull origin main
git checkout -b feature/data-model
git add src/ tools/
git commit -m "Describe your change"
git push origin feature/data-model
```
