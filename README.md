# Consumetrics — Electricity Consumption Analysis & Anomaly Detection

**An AI-powered desktop application for analyzing household electricity consumption and identifying statistically unusual usage patterns.**

Consumetrics is a Python-based application developed as a semester project for Programming for AI Lab at Hamdard University. It uses unsupervised machine learning to learn normal electricity consumption patterns and identify unusual hourly readings.

The application combines data preprocessing, feature engineering, Isolation Forest, interactive visualizations and automated insight generation in a desktop interface.

> **Important:** Consumetrics identifies statistical anomalies. It does not confirm electricity theft, faulty meters or defective appliances.

---

## Project Overview

Electricity consumption data contains patterns that can help households understand their usage and identify unusual changes.

Consumetrics processes historical electricity readings, establishes a baseline of normal consumption and uses an Isolation Forest model to flag unusual hourly observations.

The application presents its findings through an interactive dashboard, anomaly table, pattern analysis and practical recommendations.

## Key Features

- **Dataset Validation:** Checks the loaded dataset and provides validation feedback.
- **Data Preprocessing:** Handles missing readings and converts minute-level readings into hourly consumption data.
- **Feature Engineering:** Extracts relevant consumption features using training-period statistics.
- **Unsupervised Machine Learning:** Uses Isolation Forest to identify unusual consumption patterns.
- **Anomaly Severity:** Classifies flagged observations into Low, Medium and High severity.
- **Interactive Dashboard:** Displays consumption summaries and visualizations.
- **Anomaly Detection:** Provides timestamps, anomaly scores and severity information.
- **Pattern Analysis:** Identifies night-time anomalies, repeated unusual hours, consecutive anomalies and weekday/weekend differences.
- **Recommendations:** Generates practical suggestions based on observed consumption patterns.
- **Report Export:** Allows users to export anomaly results as CSV.
- **Responsive Processing:** Runs computationally intensive tasks in background threads to keep the interface responsive.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| GUI | Tkinter, ttk |
| Machine Learning | Scikit-learn |
| ML Algorithm | Isolation Forest |
| Data Processing | Pandas, NumPy |
| Visualization | Matplotlib |
| Model Persistence | Joblib |
| Development Environment | Ubuntu Linux |

## Machine Learning Methodology

Consumetrics uses the **Isolation Forest** algorithm, an unsupervised machine learning technique designed to identify observations that differ from normal data patterns.

### Processing Pipeline

1. Load and validate electricity consumption data.
2. Clean missing or invalid readings.
3. Aggregate minute-level readings into hourly observations.
4. Extract relevant consumption features.
5. Establish a baseline using training data.
6. Train the Isolation Forest model.
7. Score observations from the test period.
8. Identify unusual readings and assign severity levels.
9. Generate explanations, patterns and recommendations.

### Training and Testing Strategy

To preserve the chronological order of electricity consumption data, the project uses a time-based split rather than random train-test splitting.

| Dataset Period | Purpose |
|---|---|
| May–August 2024 | Model training |
| September 2024 | Testing and anomaly detection |

This approach evaluates the model on a later period rather than randomly mixing historical observations.

### Anomaly Evaluation

Real-world anomaly labels are not available for the household dataset. Therefore, conventional real-world classification accuracy cannot be established.

The project also uses synthetic anomaly injection to evaluate detection performance through:

- Precision
- Recall
- F1-score

Synthetic evaluation results should be interpreted separately from performance on naturally occurring household consumption data.

## Dataset

The project uses **House 31 electricity consumption data** from the LUMS Residential Energy and Weather Data Pakistan (REWD-P) dataset.

| Attribute | Details |
|---|---|
| Dataset | LUMS REWD-P |
| Household | House 31 |
| Location | Karachi, Pakistan |
| Original Resolution | One-minute readings |
| Time Coverage | November 2023 – October 2024 |
| Main Target | Electricity Usage (kW) |
| Additional Readings | Individual AC and kitchen consumption |

The application uses the household's historical readings to establish consumption patterns.

**Dataset limitation:** The analysis focuses on one household. Its learned consumption patterns should not be generalized to other households without separate training and validation.

Please respect the original dataset's licensing and redistribution conditions.

## Application Interface

Consumetrics provides four main sections:

| Section | Purpose |
|---|---|
| Overview | Consumption summaries and dashboard visualizations |
| Data Explorer | Dataset information, validation and preprocessing |
| Anomaly Detection | Flagged consumption hours and severity levels |
| Insights & Reports | Patterns, explanations, recommendations and CSV export |

## Installation and Setup

### Prerequisites

- Ubuntu Linux (or another compatible Linux distribution)
- Python 3.10 or newer
- Git
- Tkinter support

### 1. Clone the Repository

```bash
git clone -b feature/insights https://github.com/insharah-irshad/Consumetrics_AI_Project.git

cd Consumetrics_AI_Project
```

### 2. Install System Dependencies

```bash
sudo apt update

sudo apt install -y python3 python3-venv python3-tk git
```

### 3. Create a Virtual Environment

```bash
python3 -m venv venv

source venv/bin/activate
```

### 4. Install Python Dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### 5. Launch the Application

```bash
python main.py
```

## How to Use

Follow the application's workflow:

**Step 1 — Load Dataset**

Load the available household electricity consumption dataset and review its validation results.

**Step 2 — Run Preprocessing**

Execute preprocessing to prepare hourly observations and establish the training and testing periods.

**Step 3 — Train Model**

Train the Isolation Forest model using the training period.

**Step 4 — Analyze Test Month**

Run anomaly detection on the September 2024 test period.

**Step 5 — Explore Results**

Navigate through the application:

- Overview: Review consumption statistics.
- Data Explorer: Inspect the processed dataset.
- Anomaly Detection: Examine unusual readings.
- Insights & Reports: Explore patterns, recommendations and exportable results.

## Project Structure

```text
Consumetrics_AI_Project/
│
├── data/
│   ├── karachi_House31.csv
│   ├── house31_hourly.csv
│   └── consumetrics_anomaly_report.csv
│
├── files/
│   ├── ARCHITECTURE.md
│   ├── DESIGN.md
│   ├── DECISIONS.md
│   ├── STEPS.md
│   ├── TASKS.md
│   └── Consumetrics PRD.docx
│
├── models/
│   ├── consumetrics_model.joblib
│   └── isolation_forest.joblib
│
├── reports/
│   ├── final_report.md
│   ├── proposal.md
│   ├── module_summaries.md
│   ├── l6_results.txt
│   └── Consumetrics_slides.pptx
│
├── src/
│   ├── gui.py
│   ├── data_processing.py
│   ├── feature_engineering.py
│   ├── anomaly_model.py
│   ├── evaluation.py
│   ├── visualization.py
│   ├── insights.py
│   ├── anomalies_tab.py
│   ├── patterns_tab.py
│   └── pipeline.py
│
├── tools/
│   └── Development and evaluation scripts
│
├── main.py
├── requirements.txt
└── README.md
```

## Limitations

- The model is developed around a single household's consumption history.
- Real-world anomaly labels are unavailable, so actual anomaly detection accuracy cannot be established.
- Statistical anomalies do not necessarily indicate equipment faults or abnormal human activity.
- Changes in occupancy, weather, appliance usage and seasonal conditions can influence consumption patterns.
- Recommendations are based on observed data and should be verified against actual household activities.
- The current explanation system uses computed observations and rule-based insights; an external LLM integration is not part of the current implementation.

## Future Improvements

Potential extensions include:

- Comparison of multiple households.
- Local Outlier Factor (LOF) model comparison.
- Electricity consumption forecasting.
- Electricity bill estimation.
- More advanced anomaly explanations.
- Expanded evaluation using verified anomaly labels.

## Academic Information

**Course:** Programming for AI Lab  
**Degree:** Bachelor of Science in Artificial Intelligence  
**University:** Hamdard University  
**Project:** Consumetrics — Electricity Usage Analysis

## Team

- **Insharah Irshad** — Project Lead, Data Processing, Machine Learning and Insights.
- **Ashweena Khurram** — Application Development, Dashboard and Documentation.
- **Syeda Aiman Sarfaraz** — Visualizations, Anomaly Detection and Pattern Analysis.

---

**Consumetrics — Turning electricity consumption data into meaningful insights.**
