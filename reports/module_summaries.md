# Module summaries (collect from each member)

Each member fills in their own section in their own words. You must be able to explain it in the viva.

## Lead: data, features, model, evaluation, insights
- Files: `data_processing.py`, `feature_engineering.py`, `anomaly_model.py`, `evaluation.py`, `insights.py`, `recommendations.py`
- Summary (5 lines): _to be written by the lead_

## Aiman: charts, Anomalies and Patterns tabs
- Files: `visualization.py`, parts of `gui.py`
- Summary (5 lines): _to be written by Aiman_

## Ashweena: main window, Data and Dashboard tabs, documents
- Files: `main.py`, `src/gui.py` (window, Data tab, Dashboard tab), `README.md`, `reports/`
- The window is built with `ttk.Notebook` tabs, a header, and a status bar with a progress bar. Colours, fonts and spacing sit in one `THEME` dictionary at the top of `gui.py`.
- `gui.py` contains no ML code. A small `Pipeline` class is the only place that calls the other modules. If they are missing, it runs in a clearly labelled demo mode on fake data.
- Loading, preprocessing, training and analysis run in a background thread. The thread puts its result in a queue and the main thread polls it with `after(100, ...)`, because Tkinter widgets may only change in the main thread.
- Errors are caught and shown with `messagebox.showerror` in plain words, without a traceback.
- The four summary cards are computed from the hourly DataFrame: total kWh = sum of hourly kW (hourly mean kW equals kWh), average kW = mean, peak hour = `idxmax`, anomaly count = number of rows with `is_anomaly`.
