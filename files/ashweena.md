# Ashweena: Main Window, Data and Dashboard Tabs, and Documents

**Branch:** `feature/gui`
**Files you own:** `main.py`, the main window plus Data and Dashboard tabs in `src/gui.py`, `README.md`, and the documents in `reports/`
**Full steps:** `STEPS.md`, section 8 (Steps S1 to S7)

You do **not** need to wait for the model or the real data. Use the dummy files and build against them. When Inshara finishes the real data, you only change the file path.

## 1. What you are building

The window the user sees, the tab layout, the summary cards, the buttons that run each stage, and all the written documents. You follow the layout in `DESIGN.md`.

## 2. The data you build against

Run the dummy script first (see `STEPS.md` section 4). Then:

```python
import pandas as pd
hourly = pd.read_csv("data/dummy/dummy_hourly.csv", index_col="datetime", parse_dates=True)
anoms = pd.read_csv("data/dummy/dummy_anomalies.csv", index_col="datetime", parse_dates=True)
```

- `hourly`: columns `usage_kw`, `ac_kw`, `kitchen_kw`.
- `anoms`: columns `score`, `is_anomaly`, `severity`.
- The dummy data is **fake**. It must never appear in the report.

## 3. Learn from this example, then write your own

A window with tabs and a status bar:

```python
import tkinter as tk
from tkinter import ttk

root = tk.Tk()
root.title("Consumetrics: Electricity Usage Analysis")
root.geometry("1200x750")

tabs = ttk.Notebook(root)
tabs.pack(fill="both", expand=True)

data_tab = ttk.Frame(tabs)
dash_tab = ttk.Frame(tabs)
tabs.add(data_tab, text="Data")
tabs.add(dash_tab, text="Dashboard")

status = ttk.Label(root, text="Ready")
status.pack(fill="x")

root.mainloop()
```

Running slow work without freezing the window:

```python
import threading, queue
q = queue.Queue()

def worker():
    result = slow_function()      # for example training the model
    q.put(result)

def check():
    try:
        result = q.get_nowait()
        status.config(text="Done")
    except queue.Empty:
        root.after(100, check)    # look again in 100 ms

threading.Thread(target=worker, daemon=True).start()
root.after(100, check)
```

Only the main thread should change widgets. That is why the worker puts its result in a queue.

## 4. Checklist

**Window**
- [ ] Setup done (`STEPS.md` section 3), `python3-tk` installed, dummy data created
- [ ] Practice: a tiny window with a label, a button and an entry
- [ ] Main window 1200 x 750 with `ttk.Notebook` tabs: Data, Dashboard, Anomalies, Insights and Report
- [ ] Status bar with text and a progress bar
- [ ] `main.py` just starts the app

**Data tab**
- [ ] Show which dataset is loaded
- [ ] "Browse other CSV" button using `tkinter.filedialog`
- [ ] Validation summary (rows, date range, missing values). Dummy text until Inshara's `validate` exists
- [ ] "Run preprocessing" button, disabled until valid

**Dashboard tab**
- [ ] Four summary cards: total kWh, average kW, peak hour, anomaly count (calculate from the DataFrames)
- [ ] Main chart area (use Aiman's `plot_consumption` when ready)
- [ ] "Train model" and "Analyze test month" buttons, disabled until their previous step is done

**Behaviour**
- [ ] Background thread and queue for slow tasks
- [ ] `try/except` with `messagebox.showerror` and a readable message, no tracebacks
- [ ] Follow `DESIGN.md` colours, spacing and wording

**Documents**
- [ ] `README.md`: what it is, install commands, how to run (`python3 main.py`), dataset credit (LUMS REWD-P)
- [ ] Project proposal, based on `PRD.md`
- [ ] Final report: method, results, limitations (no accuracy claims on real data)
- [ ] Presentation slides
- [ ] Collect a short summary of each member's module

**Finish**
- [ ] Push to `feature/gui`, open a Pull Request
- [ ] Switch to real data when Inshara announces it

## 5. Concepts to learn

1. Tkinter basics: frames, buttons, labels, `grid` and `pack`
2. `ttk.Notebook` (tabs)
3. Threads and queues in Tkinter
4. Message boxes and file dialogs
5. Basic Pandas: `sum`, `mean`, `idxmax` for the summary cards

## 6. Viva questions you must answer

1. How does the GUI connect to the ML code? Why is no ML code inside the GUI?
2. Why do slow tasks run in a thread? What would happen otherwise?
3. What do the four summary cards show and how are they calculated?
4. Why are some buttons disabled?
5. What happens when something goes wrong, such as a bad CSV?
6. What does the README tell a new user to do?
7. What are the limitations of this project?

## 7. Ask for help when

- The window freezes or crashes. Send the exact error and your code.
- You don't understand a line. Ask before you commit it.

## 8. Progress notes

| Date | What I did | Problem / question |
|---|---|---|
| | | |

## 9. Git

```bash
git pull origin main
git checkout -b feature/gui
git add main.py src/gui.py README.md
git commit -m "Describe your change"
git push origin feature/gui
```
