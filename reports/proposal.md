# Project Proposal: Consumetrics

**AI-Based Residential Electricity Consumption Anomaly Detection and Behavioral Analysis System**

Course: Programming for AI Lab, BS Artificial Intelligence, 5th Semester, Hamdard University
Team: Aiman, Ashweena and the project lead (3 members)
Date: December 2026

## 1. Problem

Most household electricity tools show totals or bills. They do not say when usage was unusual compared with that household's own normal behaviour. Fixed rules such as "alert above X kW" ignore the time of day, the day of the week and the household's habits.

## 2. Proposed solution

Consumetrics is a Python desktop application that learns one household's normal usage pattern from historical data and flags hours that deviate from it. It then explains each flagged hour in plain language and suggests what the user could review.

In one line: Isolation Forest finds unusual hours, our code finds the patterns behind them, a language model phrases the explanation, and the user sees charts and suggestion cards.

## 3. Objectives

1. Load, validate and clean real household data, and aggregate it to hourly records.
2. Build features from the data (hour, weekday, night flag, previous-hour change, rolling average, deviation from the household's baseline, AC share).
3. Train an Isolation Forest on May to August 2024 and score September 2024.
4. Show scores, severity levels (Low, Medium, High) and explanations.
5. Evaluate the method honestly with synthetic anomalies (precision, recall, F1).
6. Deliver a Tkinter desktop dashboard that runs offline on Ubuntu with free tools.

## 4. Dataset

LUMS REWD-P (Residential Energy and Weather Data Pakistan), House 31 (Karachi): 525,600 one-minute readings in kW from 1 Nov 2023 to 30 Oct 2024, with whole-house, three bedroom AC circuits and kitchen columns. The chosen window is May to September 2024 (complete data, one season). Training: May to August. Test: September.

## 5. Method

- Aggregate minute power to hourly mean kW (equal to kWh for the hour).
- Split in time order with no shuffling. Baselines are computed from training months only, so no future data leaks in.
- Unsupervised Isolation Forest (scikit-learn) with a fixed random seed.
- Real September data is inspected through scores and charts only. Precision, recall and F1 are computed only on a copy of September with known injected spikes and drops.
- Optional extras if time allows: Local Outlier Factor comparison, usage forecasting.

## 6. Application

A Tkinter app with tabs: Data, Dashboard, Anomalies, Insights and Report (plus Patterns, Model and Evaluation if time allows). Slow work runs in a background thread so the window never freezes. If the AI explanation service is unavailable, the app shows a plain-facts card, so the core never depends on the internet.

## 7. Team and work split

| Member | Work |
|---|---|
| Project lead | Data processing, features, model, synthetic evaluation, insights and AI explanation |
| Aiman | Charts, Anomalies and Patterns tabs |
| Ashweena | Main window, Data and Dashboard tabs, README, documents |

## 8. Scope and honest limits

The system detects statistically unusual hours. It does not confirm theft, meter faults or appliance faults, does not identify exact causes, does not promise bill savings, and makes no accuracy claim on real data because no verified labels exist. It covers one house and one period. Usage falls from about 1,500 kWh in July to about 1,000 kWh in September, so some flags may reflect the cooling trend.

## 9. Timeline

| Week | Goal |
|---|---|
| 1 | Repo set up, data processing finished |
| 2 | Features and Isolation Forest working in the terminal |
| 3 | Synthetic evaluation and charts |
| 4 | Insights and GUI MVP |
| 5 | AI explanation, export, polish |
| 6 | Documentation, slides, viva practice |

## 10. Tools

Python, Pandas, NumPy, scikit-learn, Matplotlib, Joblib, Tkinter, Git and GitHub. All free, running on Ubuntu.

## 11. Dataset credit

LUMS REWD-P, Lahore University of Management Sciences. Usage terms to be checked before any redistribution.
