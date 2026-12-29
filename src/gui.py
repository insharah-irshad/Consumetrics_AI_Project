"""Consumetrics desktop app (Tkinter).

This file only builds the interface and calls functions from the other modules.
It contains NO machine-learning code (DECISIONS.md, D9).

Owner of this file's main window, Data tab and Dashboard tab: Ashweena.
Other tabs are plugged in by teammates (see TAB PLUG-IN POINTS near the bottom).

Slow work (loading, training, scoring) runs in a background thread. The thread
puts its result in a queue and the main thread polls the queue with after(),
because Tkinter widgets may only be changed from the main thread.
"""
import importlib
import logging
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter.font as tkfont
from types import SimpleNamespace

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

log = logging.getLogger("consumetrics")

# --------------------------------------------------------------------------
# Constants: colours, fonts, spacing (DESIGN.md sections 4 and 9)
# --------------------------------------------------------------------------
THEME = {
    "bg": "#F6F8F7",
    "card": "#FFFFFF",
    "border": "#E5EBE8",
    "text": "#243746",
    "muted": "#7B8B8A",
    "accent": "#168C83",
    "line": "#398FBA",
    "anomaly": "#E47768",
    "sev_low": "#E8B75B",
    "sev_medium": "#E58B55",
    "sev_high": "#D96B67",
    "disabled_bg": "#DCE5E1",
}
# Change FONT_SCALE (for example to 1.3) to make everything bigger for a projector.
FONT_SCALE = 1.0
FONT_SIZES = {"header": 16, "card": 22, "body": 11, "label": 10, "status": 10}
PAD = 12        # around panels
GAP = 8         # between related elements
SECTION = 16    # between sections

ROOT = Path(__file__).resolve().parent.parent
HOURLY_DATA = ROOT / "data" / "house31_hourly.csv"                  # real file from the data member
DUMMY_HOURLY = ROOT / "data" / "dummy" / "dummy_hourly.csv"
DUMMY_ANOMALIES = ROOT / "data" / "dummy" / "dummy_anomalies.csv"
MODEL_PATH = ROOT / "models" / "consumetrics_model.joblib"

REQUIRED_COLUMNS = ["usage_kw", "ac_kw", "kitchen_kw"]
TRAIN_END = pd.Timestamp("2024-08-31 23:00")   # training: May-Aug, test: Sep (D5)
ANOMALY_COLUMNS = ["score", "is_anomaly", "severity"]


class UserError(Exception):
    """An error whose message is already written for the end user."""


# --------------------------------------------------------------------------
# Backend adapter: the ONLY place where gui.py touches other modules.
# If a teammate's module is missing, the app runs in DEMO MODE on fake data.
# --------------------------------------------------------------------------
def _try_import(name):
    try:
        return importlib.import_module(f"src.{name}")
    except ModuleNotFoundError as exc:
        if exc.name == f"src.{name}":      # module simply not written yet
            return None
        log.warning("Could not import src.%s: %s", name, exc)
        return None
    except Exception as exc:               # a teammate's file has a bug: don't crash the GUI
        log.warning("Could not import src.%s: %s", name, exc)
        return None


def _has(module, *names):
    return module is not None and all(hasattr(module, n) for n in names)


def validate_hourly(df):
    """Check an hourly DataFrame and return a report dict (never raises)."""
    report = {"rows": len(df), "start": None, "end": None, "missing": 0,
              "missing_cols": [], "problems": [], "ok": False}
    if "Usage (kW)" in df.columns:
        report["problems"].append(
            "This looks like the raw minute-level file. Please choose the hourly "
            "file (columns usage_kw, ac_kw, kitchen_kw).")
        return report
    report["missing_cols"] = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    for col in report["missing_cols"]:
        report["problems"].append(f"Column '{col}' not found")
    if not isinstance(df.index, pd.DatetimeIndex):
        report["problems"].append("The first column must hold dates and times")
        return report
    if len(df):
        report["start"], report["end"] = df.index.min(), df.index.max()
    if not df.index.is_monotonic_increasing:
        report["problems"].append("Rows are not in date order")
    if df.index.has_duplicates:
        report["problems"].append("Some date and time values appear twice")
    present = [c for c in REQUIRED_COLUMNS if c in df.columns]
    report["missing"] = int(df[present].isna().sum().sum()) if present else 0
    if len(df) and report["start"] is not None:
        if (df.index <= TRAIN_END).sum() == 0:
            report["problems"].append("No data found for the training months (May to Aug 2024)")
        if (df.index > TRAIN_END).sum() == 0:
            report["problems"].append("No data found for the test month (Sep 2024)")
    else:
        report["problems"].append("The file has no rows")
    report["ok"] = not report["problems"]
    return report


class Pipeline:
    """Thin layer between the GUI and the backend modules."""

    def __init__(self):
        self.data_processing = _try_import("data_processing")
        self.features = _try_import("feature_engineering")
        self.model_mod = _try_import("anomaly_model")
        self.viz = _try_import("visualization")
        self.insights = _try_import("insights")
        self.real_model = (_has(self.features, "fit_baseline", "build_features")
                           and _has(self.model_mod, "train", "score", "save_model"))

    @property
    def demo_mode(self):
        return not self.real_model

    def default_data_path(self):
        if HOURLY_DATA.exists():
            return HOURLY_DATA
        return DUMMY_HOURLY

    def load_hourly(self, path):
        """Return (hourly or None, validation report). Raises UserError if unreadable."""
        path = Path(path)
        if not path.exists():
            raise UserError(f"The file '{path.name}' was not found. "
                            "Run tools/make_dummy_data.py or choose another file.")
        try:
            df = pd.read_csv(path, index_col=0, parse_dates=True)
        except Exception as exc:
            raise UserError(f"Could not read '{path.name}' as a CSV file. "
                            f"Please choose a valid hourly CSV. ({exc})")
        report = validate_hourly(df)
        return (df if report["ok"] else None), report

    def split(self, hourly):
        if _has(self.data_processing, "split_train_test"):
            return self.data_processing.split_train_test(hourly, TRAIN_END)
        return hourly.loc[:TRAIN_END].copy(), hourly.loc[TRAIN_END + pd.Timedelta(hours=1):].copy()

    def train(self, hourly, train):
        if self.demo_mode:
            time.sleep(1.5)                     # pretend to train, to show the progress bar
            return SimpleNamespace(model=None, baseline=None, demo=True)
        baseline = self.features.fit_baseline(train)
        feats = self.features.build_features(hourly, baseline)
        features_train = feats.loc[feats.index.intersection(train.index)]

        bundle = self.model_mod.train(features_train, baseline)

        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.model_mod.save_model(bundle, MODEL_PATH)

        return SimpleNamespace(
            model=bundle,
            baseline=baseline,
            demo=False
        )

    def analyze(self, hourly, test, trained):
        if self.demo_mode:
            time.sleep(1.0)
            if not DUMMY_ANOMALIES.exists():
                raise UserError("Demo results file is missing. Run tools/make_dummy_data.py first.")
            anoms = pd.read_csv(DUMMY_ANOMALIES, index_col="datetime", parse_dates=True)
            return anoms
        feats = self.features.build_features(hourly, trained.baseline)
        features_test = feats.loc[feats.index.intersection(test.index)]
        results = self.model_mod.score(trained.model, features_test)
        return self.model_mod.build_anomaly_table(hourly, results, trained.baseline)

    def consumption_figure(self, hourly, anomalies, test_start):
        if _has(self.viz, "plot_consumption"):
            fig = self.viz.plot_consumption(hourly, anomalies)
            pyplot = sys.modules.get("matplotlib.pyplot")
            if pyplot is not None:
                pyplot.close(fig)               # keep it usable, stop pyplot tracking it
            return fig
        return fallback_consumption_figure(hourly, anomalies, test_start)


def fallback_consumption_figure(hourly, anomalies, test_start):
    """Simple stand-in chart used until the charts member's plot_consumption exists."""
    fig = Figure(figsize=(9, 4), dpi=100, constrained_layout=True)
    ax = fig.add_subplot(111)
    ax.plot(hourly.index, hourly["usage_kw"], color=THEME["line"], linewidth=0.8)
    if anomalies is not None and len(anomalies) and "is_anomaly" in anomalies:
        flagged = anomalies[anomalies["is_anomaly"].astype(bool)].index
        flagged = flagged.intersection(hourly.index)
        ax.scatter(flagged, hourly.loc[flagged, "usage_kw"], color=THEME["anomaly"],
                   s=14, zorder=3, label="Unusual hour")
        ax.legend(loc="upper left")
    if test_start is not None and test_start < hourly.index.max():
        ax.axvspan(test_start, hourly.index.max(), color=THEME["border"], alpha=0.4, lw=0)
    ax.set_title("Electricity usage over time")
    ax.set_xlabel("Date")
    ax.set_ylabel("Usage (kW per hour)")
    ax.grid(True, linewidth=0.5, alpha=0.5)
    fig.autofmt_xdate()
    return fig


def summary_stats(hourly, anomalies):
    """Numbers for the four dashboard cards. Hourly mean kW equals kWh for that hour."""
    usage = hourly["usage_kw"]
    peak_ts = usage.idxmax()
    stats = {
        "total_kwh": float(usage.sum()),
        "avg_kw": float(usage.mean()),
        "peak_time": peak_ts,
        "peak_kw": float(usage.loc[peak_ts]),
        "anomalies": None,
    }
    if anomalies is not None:
        stats["anomalies"] = int(anomalies["is_anomaly"].astype(bool).sum())
    return stats


# --------------------------------------------------------------------------
# Small reusable widgets
# --------------------------------------------------------------------------
def make_fonts(root):
    available = ["Inter", "Ubuntu", "DejaVu Sans"]
    try:
        import subprocess
        installed = subprocess.check_output(
            ["fc-list", ":", "family"], text=True
        ).lower()
        base = next(
            (name for name in available if name.lower() in installed),
            tkfont.nametofont("TkDefaultFont").actual()["family"]
        )
    except Exception:
        base = tkfont.nametofont("TkDefaultFont").actual()["family"]

    s = lambda key: max(8, round(FONT_SIZES[key] * FONT_SCALE))
    return {
        "header": (base, s("header"), "bold"),
        "card": (base, s("card"), "bold"),
        "body": (base, s("body")),
        "bold": (base, s("body"), "bold"),
        "label": (base, s("label")),
        "status": (base, s("status")),
    }

class SummaryCard(tk.Frame):
    """Premium KPI card with lightweight animated numeric values."""

    def __init__(self, parent, title, fonts):
        super().__init__(
            parent, bg=THEME["card"],
            highlightbackground=THEME["border"],
            highlightthickness=1, padx=PAD, pady=PAD
        )
        self._animation_id = None

        tk.Frame(self, bg=THEME["accent"], height=3).pack(fill="x", pady=(0, 10))

        self._title = tk.Label(
            self, text=title.upper(), font=fonts["label"],
            bg=THEME["card"], fg=THEME["muted"], anchor="w"
        )
        self._value = tk.Label(
            self, text="--", font=fonts["card"],
            bg=THEME["card"], fg=THEME["accent"], anchor="w"
        )
        self._note = tk.Label(
            self, text=" ", font=fonts["label"],
            bg=THEME["card"], fg=THEME["muted"], anchor="w"
        )

        for widget in (self._title, self._value, self._note):
            widget.pack(fill="x")

    def set(self, value, note=" "):
        if self._animation_id is not None:
            self.after_cancel(self._animation_id)
            self._animation_id = None

        self._note.config(text=note)

        try:
            target = float(str(value).replace(",", ""))
            if not target == target or abs(target) > 1e12:
                raise ValueError

            decimals = len(str(value).replace(",", "").split(".")[-1]) if "." in str(value) else 0
            start = 0.0
            steps = 18

            def animate(step=1):
                current = target * step / steps
                if decimals:
                    display = f"{current:,.{decimals}f}"
                else:
                    display = f"{current:,.0f}"
                self._value.config(text=display)

                if step < steps:
                    self._animation_id = self.after(
                        18, lambda: animate(step + 1)
                    )
                else:
                    self._animation_id = None
                    self._value.config(text=str(value))

            animate()
        except (ValueError, TypeError):
            self._value.config(text=str(value))


def section(parent, title, fonts):
    """A white panel with a bold title. Returns (outer, inner) frames."""
    outer = tk.Frame(parent, bg=THEME["card"], highlightbackground=THEME["border"],
                     highlightthickness=1)
    tk.Label(outer, text=title, font=fonts["bold"], bg=THEME["card"], fg=THEME["text"],
             anchor="w").pack(fill="x", padx=PAD, pady=(PAD, GAP))
    inner = tk.Frame(outer, bg=THEME["card"])
    inner.pack(fill="both", expand=True, padx=PAD, pady=(0, PAD))
    return outer, inner


# --------------------------------------------------------------------------
# Data tab
# --------------------------------------------------------------------------
class DataTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame", padding=PAD)
        self.app = app
        f = app.fonts

        outer, box = section(self, "Dataset", f)
        outer.pack(fill="x", pady=(0, 20))
        self.dataset_label = tk.Label(box, text="Loading...", font=f["body"], bg=THEME["card"],
                                      fg=THEME["text"], anchor="w")
        self.dataset_label.pack(side="left", padx=4, pady=5)
        self.browse_btn = ttk.Button(box, text="Browse other CSV", command=self.browse)
        self.browse_btn.pack(side="right")

        outer, box = section(self, "Validation", f)
        outer.pack(fill="x", pady=(0, 20))
        self.v_rows = self._field(box, "Rows", 0)
        self.v_period = self._field(box, "Period", 1)
        self.v_missing = self._field(box, "Missing values", 2)
        self.v_columns = self._field(box, "Columns found", 3)
        for col in range(4):
            box.columnconfigure(col, weight=1)

        self.v_problem = tk.Label(
            box, text="", font=f["body"], bg=THEME["card"],
            fg=THEME["anomaly"], anchor="w", justify="left",
            wraplength=900
        )
        self.v_problem.grid(
            row=1, column=0, columnspan=4, sticky="ew", pady=(14, 0)
        )

        outer, box = section(self, "Analysis period", f)
        outer.pack(fill="x", pady=(0, 20))
        self.period_label = tk.Label(
            box, text="Training: May to Aug 2024      Test: Sep 2024", font=f["body"],
            bg=THEME["card"], fg=THEME["text"], anchor="w", justify="left")
        self.period_label.pack(anchor="w", padx=4, pady=5)

        row = ttk.Frame(self)
        row.pack(fill="x")
        self.run_btn = ttk.Button(row, text="Run preprocessing", style="Accent.TButton",
                                  command=self.run_preprocessing)
        self.run_btn.pack(side="left")
        self.hint = tk.Label(row, text="", font=f["label"], bg=THEME["bg"], fg=THEME["muted"])
        self.hint.pack(side="left", padx=GAP * 2)

        # Dataset preview
        preview_outer, preview_box = section(self, "Dataset Preview", f)
        preview_outer.pack(fill="x", expand=False, pady=(0, 14))

        self.preview_table = ttk.Treeview(
            preview_box, show="headings", height=5
        )
        preview_y = ttk.Scrollbar(
            preview_box, orient="vertical",
            command=self.preview_table.yview
        )
        self.preview_table.configure(yscrollcommand=preview_y.set)
        self.preview_table.pack(side="left", fill="both", expand=True)
        preview_y.pack(side="right", fill="y")



    def _field(self, parent, label, row):
        f = self.app.fonts

        card = tk.Frame(
            parent, bg="#F8FAF9",
            highlightbackground=THEME["border"],
            highlightthickness=1, padx=12, pady=12
        )
        card.grid(
            row=0, column=row, sticky="nsew",
            padx=(0 if row == 0 else 9, 0), pady=3
        )

        tk.Label(
            card, text=label.upper(), font=f["label"],
            bg="#F8FAF9", fg=THEME["muted"], anchor="w"
        ).pack(anchor="w")

        value = tk.Label(
            card, text="--", font=f["bold"],
            bg="#F8FAF9", fg=THEME["text"], anchor="w"
        )
        value.pack(anchor="w", pady=(7, 0))
        return value

    # ---- actions ----
    def browse(self):
        path = filedialog.askopenfilename(
            title="Choose an hourly CSV file",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if path:
            self.app.load_dataset(Path(path), bundled=False)

    def run_preprocessing(self):
        self.app.run_preprocessing()

    # ---- display ----
    def show_validation(self, name, report, bundled):
        tag = "bundled" if bundled else "your file"
        self.dataset_label.config(text=f"{name} ({tag})")
        self.v_rows.config(text=f"{report['rows']:,}")
        if report["start"] is not None:
            self.v_period.config(text=f"{report['start']:%d %b %Y} to {report['end']:%d %b %Y}")
        else:
            self.v_period.config(text="--")
        missing = int(report["missing"])
        self.v_missing.config(
            text=f"{missing:,}",
            fg=THEME["anomaly"] if missing else THEME["accent"]
        )

        if report["missing_cols"]:
            self.v_columns.config(
                text="Missing: " + ", ".join(report["missing_cols"]),
                fg=THEME["anomaly"]
            )
        else:
            self.v_columns.config(text="All present", fg=THEME["accent"])

        self.v_rows.config(fg=THEME["text"])
        self.v_period.config(fg=THEME["text"])
        self.v_problem.config(text="\n".join(report["problems"]))
        self.refresh_preview()

    def refresh_preview(self):
        hourly = self.app.state.hourly

        if hourly is None or hourly.empty:
            self.preview_table["columns"] = ()
            return

        columns = ["datetime"] + list(hourly.columns)
        self.preview_table["columns"] = columns

        for col in columns:
            self.preview_table.heading(
                col, text="Date & Time" if col == "datetime" else str(col)
            )
            self.preview_table.column(
                col, width=145, minwidth=90, anchor="center"
            )

        self.preview_table.delete(*self.preview_table.get_children())

        for timestamp, row in hourly.head(10).iterrows():
            values = [timestamp.strftime("%d %b %Y, %H:%M")]
            for value in row.tolist():
                if pd.isna(value):
                    values.append("--")
                elif isinstance(value, (int, float)):
                    values.append(f"{value:,.2f}")
                else:
                    values.append(str(value))
            self.preview_table.insert("", "end", values=values)

    def refresh_buttons(self):
        s = self.app.state
        can_run = s.valid and not s.preprocessed and not self.app.busy
        self.run_btn.config(state="normal" if can_run else "disabled")
        self.browse_btn.config(state="disabled" if self.app.busy else "normal")
        if not s.valid:
            self.hint.config(text="Load a valid file first.")
        elif s.preprocessed:
            self.hint.config(text="Preprocessing done. Go to the Dashboard tab.")
        else:
            self.hint.config(text="")

    def show_split(self, train, test):
        self.period_label.config(
            text=f"Training: May to Aug 2024 ({len(train):,} hours)      "
                 f"Test: Sep 2024 ({len(test):,} hours)")


# --------------------------------------------------------------------------
# Dashboard tab
# --------------------------------------------------------------------------
class DashboardTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame", padding=PAD)
        self.app = app
        f = app.fonts

        cards = ttk.Frame(self)
        cards.pack(fill="x", pady=(0, 22))
        self.cards = {}
        for i, (key, title) in enumerate([("total", "Total kWh"), ("avg", "Average kW"),
                                          ("peak", "Peak hour"), ("anoms", "Anomalies found")]):
            card = SummaryCard(cards, title, f)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
            cards.columnconfigure(i, weight=1, uniform="cards")
            self.cards[key] = card

        row = ttk.Frame(self)
        row.pack(side="bottom", fill="x")
        self.train_btn = ttk.Button(row, text="Train model", style="Accent.TButton",
                                    command=self.app.train_model)
        self.train_btn.pack(side="left")
        self.analyze_btn = ttk.Button(row, text="Analyze test month", style="Accent.TButton",
                                      command=self.app.analyze_test_month)
        self.analyze_btn.pack(side="left", padx=(GAP, 0))
        self.hint = tk.Label(row, text="", font=f["label"], bg=THEME["bg"], fg=THEME["muted"])
        self.hint.pack(side="left", padx=GAP * 2)

        outer = tk.Frame(self, bg=THEME["card"], highlightbackground=THEME["border"],
                         highlightthickness=1)
        outer.pack(fill="both", expand=True, pady=(0, GAP))
        self.chart_frame = tk.Frame(outer, bg=THEME["card"])
        self.chart_frame.pack(fill="both", expand=True, padx=2, pady=2)
        self.empty_msg = tk.Label(self.chart_frame, text="No data loaded yet.", font=f["body"],
                                  bg=THEME["card"], fg=THEME["muted"])
        self.empty_msg.pack(expand=True)

        self._canvas = None

    def refresh(self):
        """Redraw the cards and the chart from the app state."""
        s = self.app.state
        if s.hourly is None:
            for card in self.cards.values():
                card.set("--")
            self._clear_chart("No data loaded yet.")
            return
        st = summary_stats(s.hourly, s.anomalies)
        self.cards["total"].set(f"{st['total_kwh']:,.0f}",
                                f"{s.hourly.index.min():%b} to {s.hourly.index.max():%b %Y}")
        self.cards["avg"].set(f"{st['avg_kw']:.2f}", "kW, all hours")
        self.cards["peak"].set(f"{st['peak_time']:%d %b, %H:%M}", f"{st['peak_kw']:.2f} kW")
        if st["anomalies"] is None:
            self.cards["anoms"].set("--", "Analyze the test month first")
        else:
            self.cards["anoms"].set(str(st["anomalies"]), "unusual hours in the test month")
        test_start = s.test.index.min() if s.test is not None and len(s.test) else None
        self.show_figure(self.app.pipeline.consumption_figure(s.hourly, s.anomalies, test_start))

    def _clear_chart(self, message):
        for w in self.chart_frame.winfo_children():
            w.destroy()
        self._canvas = None
        tk.Label(self.chart_frame, text=message, font=self.app.fonts["body"],
                 bg=THEME["card"], fg=THEME["muted"]).pack(expand=True)

    def show_figure(self, fig):
        for w in self.chart_frame.winfo_children():
            w.destroy()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        toolbar = NavigationToolbar2Tk(canvas, self.chart_frame, pack_toolbar=False)
        toolbar.update()
        toolbar.pack(side="bottom", fill="x")
        canvas.get_tk_widget().pack(fill="both", expand=True)
        canvas.draw()
        self._canvas = canvas

    def refresh_buttons(self):
        s, busy = self.app.state, self.app.busy
        self.train_btn.config(state="normal" if s.preprocessed and not busy else "disabled")
        self.analyze_btn.config(state="normal" if s.trained and not busy else "disabled")
        if not s.preprocessed:
            self.hint.config(text="Step 1: run preprocessing on the Data tab.")
        elif not s.trained:
            self.hint.config(text="Step 2: train the model.")
        elif s.anomalies is None:
            self.hint.config(text="Step 3: analyze the test month.")
        else:
            self.hint.config(text="Done. See the Anomalies and Insights tabs.")


# --------------------------------------------------------------------------
# TAB PLUG-IN POINTS
# A tab for Anomalies / Insights / Patterns / ... is any ttk.Frame subclass whose
# constructor is (parent, app). It may define:
#     on_anomalies(self, anomalies_df)   called after "Analyze test month"
#     on_data(self, hourly_df)           called after new data is loaded
# Replace the PlaceholderTab entries in App.TAB_PLAN with the real classes.
# --------------------------------------------------------------------------
class PlaceholderTab(ttk.Frame):
    def __init__(self, parent, app, title="", owner=""):
        super().__init__(parent, style="TFrame", padding=PAD)
        self.app = app
        self.label = tk.Label(
            self, text=f"{title}\\n\\nThis tab is built by {owner} and will plug in here.",
            font=app.fonts["body"], bg=THEME["bg"], fg=THEME["muted"], justify="center")
        self.label.pack(expand=True)
        self._title, self._owner = title, owner

    def on_anomalies(self, anomalies):
        n = int(anomalies["is_anomaly"].astype(bool).sum())
        self.label.config(
            text=f"{self._title}\\n\\n{n} unusual hours were found.\\n"
                 f"The full view is built by {self._owner} and will plug in here.")


class AnomaliesTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame", padding=PAD)
        self.app = app

        ttk.Label(
            self, text="Detected Anomalies",
            font=app.fonts["header"]
        ).pack(anchor="w", pady=(0, GAP))

        summary_card = tk.Frame(
            self, bg=THEME["card"],
            highlightbackground=THEME["border"],
            highlightthickness=1, padx=15, pady=13
        )
        summary_card.pack(fill="x", pady=(4, 16))

        self.summary = tk.Label(
            summary_card, text="Run anomaly analysis to see results.",
            font=app.fonts["body"], bg=THEME["card"],
            fg=THEME["text"], anchor="w"
        )
        self.summary.pack(fill="x")

        table_frame = tk.Frame(
            self, bg=THEME["card"],
            highlightbackground=THEME["border"],
            highlightthickness=1, padx=5, pady=5
        )
        table_frame.pack(fill="both", expand=True, pady=(0, 12))

        columns = ("datetime", "score", "severity")
        self.table = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=15
        )

        self.table.heading("datetime", text="Date and Time")
        self.table.heading("score", text="Anomaly Score")
        self.table.heading("severity", text="Severity")

        self.table.column("datetime", width=220, anchor="center")
        self.table.column("score", width=160, anchor="center")
        self.table.column("severity", width=140, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.table.yview
        )
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.table.tag_configure("High", background="#FCEAE8", foreground="#A9433D")
        self.table.tag_configure("Medium", background="#FFF2E4", foreground="#A65D35")
        self.table.tag_configure("Low", background="#FFF8E5", foreground="#87651D")

        tk.Label(
            self,
            text="STATISTICAL ALERTS  ·  Unusual usage does not confirm an appliance fault or electricity theft.",
            font=app.fonts["label"], bg=THEME["bg"],
            fg=THEME["muted"], anchor="w", justify="left",
            wraplength=850
        ).pack(anchor="w", pady=(8, 0))

    def on_anomalies(self, anomalies):
        for item in self.table.get_children():
            self.table.delete(item)

        flagged = anomalies.loc[
            anomalies["is_anomaly"].astype(bool)
        ]

        total = len(flagged)
        counts = flagged["severity"].value_counts()

        self.summary.config(
            text=(
                f"Total unusual hours: {total}    |    "
                f"High: {counts.get('High', 0)}    "
                f"Medium: {counts.get('Medium', 0)}    "
                f"Low: {counts.get('Low', 0)}"
            )
        )

        for timestamp, row in flagged.iterrows():
            self.table.insert(
                "",
                "end",
                values=(
                    timestamp.strftime("%d %b %Y, %H:%M"),
                    f"{float(row['score']):.4f}",
                    row["severity"]
                ),
                tags=(str(row["severity"]),)
            )



class InsightsReportTab(ttk.Frame):
    """Display anomaly patterns, explain selected hours and export a CSV report."""

    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame", padding=PAD)
        self.app = app
        self.anomalies = None

        # Scrollable content area keeps every section accessible.
        shell = ttk.Frame(self, style="TFrame")
        shell.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            shell, background=THEME["bg"],
            highlightthickness=0, borderwidth=0
        )
        scrollbar = ttk.Scrollbar(
            shell, orient="vertical", command=self.canvas.yview
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.content = ttk.Frame(self.canvas, style="TFrame")
        self.content_window = self.canvas.create_window(
            (0, 0), window=self.content, anchor="nw"
        )

        self.content.bind(
            "<Configure>",
            lambda event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.content_window, width=event.width
            )
        )


        ttk.Label(
            self.content, text="Insights and Report", font=app.fonts["header"]
        ).pack(anchor="w", pady=(0, GAP))

        self.summary = ttk.Label(
            self.content, text="Run anomaly analysis to generate insights.",
            font=app.fonts["body"]
        )
        self.summary.pack(anchor="w", pady=(0, GAP))

        buttons = ttk.Frame(self.content)
        buttons.pack(fill="x", pady=(0, GAP))

        ttk.Button(
            buttons, text="Refresh Insights", command=self.refresh
        ).pack(side="left", padx=(0, GAP))

        ttk.Button(
            buttons, text="Export CSV Report", command=self.export_report
        ).pack(side="left")

        # Premium insight cards: wider evidence panel, compact action panel.
        insight_panels = tk.Frame(self.content, bg=THEME["bg"])
        insight_panels.pack(fill="x", pady=(12, 18))
        insight_panels.columnconfigure(0, weight=3)
        insight_panels.columnconfigure(1, weight=2)

        patterns_frame = tk.Frame(
            insight_panels, bg=THEME["card"],
            highlightthickness=1, highlightbackground=THEME["border"],
            padx=14, pady=12
        )
        patterns_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        recommendations_frame = tk.Frame(
            insight_panels, bg=THEME["card"],
            highlightthickness=1, highlightbackground=THEME["border"],
            padx=14, pady=12
        )
        recommendations_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        tk.Label(
            patterns_frame, text="OVERALL PATTERNS",
            font=app.fonts["bold"], bg=THEME["card"],
            fg=THEME["accent"], anchor="w"
        ).pack(fill="x", pady=(0, 9))

        self.patterns_box = tk.Text(
            patterns_frame, height=6, wrap="word",
            font=app.fonts["body"], bg="#F8FAF9",
            fg=THEME["text"], relief="flat", borderwidth=0,
            highlightthickness=0, padx=10, pady=10,
            spacing1=3, spacing3=3
        )
        self.patterns_box.pack(fill="both", expand=True)
        self._set_text(
            self.patterns_box,
            "Patterns will appear after anomaly analysis."
        )

        tk.Label(
            recommendations_frame, text="RECOMMENDED ACTIONS",
            font=app.fonts["bold"], bg=THEME["card"],
            fg=THEME["accent"], anchor="w"
        ).pack(fill="x", pady=(0, 9))

        self.recommendations_box = tk.Text(
            recommendations_frame, height=6, wrap="word",
            font=app.fonts["body"], bg="#F8FAF9",
            fg=THEME["text"], relief="flat", borderwidth=0,
            highlightthickness=0, padx=10, pady=10,
            spacing1=3, spacing3=3
        )
        self.recommendations_box.pack(fill="both", expand=True)
        self._set_text(
            self.recommendations_box,
            "Evidence-based suggestions will appear after analysis."
        )

        ttk.Label(
            self.content, text="Anomaly Details — Select a row to investigate",
            font=app.fonts["bold"]
        ).pack(anchor="w", pady=(GAP, 2))

        table_frame = ttk.Frame(self.content)
        table_frame.pack(fill="both", expand=True)

        columns = ("time", "actual", "usual", "severity")
        self.table = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=5
        )

        headings = {
            "time": "Date and Time",
            "actual": "Actual kW",
            "usual": "Usual kW",
            "severity": "Severity",
        }
        widths = {"time": 220, "actual": 120, "usual": 120, "severity": 120}

        for col in columns:
            self.table.heading(col, text=headings[col])
            self.table.column(col, width=widths[col], anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.table.yview
        )
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.table.bind("<<TreeviewSelect>>", self.show_explanation)

        ttk.Label(
            self.content, text="Selected Hour Explanation",
            font=app.fonts["bold"]
        ).pack(anchor="w", pady=(GAP, 2))

        self.explanation = tk.Text(
            self.content, height=5, wrap="word", font=app.fonts["body"],
            bg=THEME["card"], fg=THEME["text"], relief="flat",
            borderwidth=0, highlightthickness=0, padx=10, pady=8
        )
        self.explanation.pack(fill="x")

        self._set_text(
            self.explanation,
            "Select an unusual hour above to see its explanation."
        )

        ttk.Label(
            self.content,
            text="Statistical anomaly flags are not confirmed appliance faults or electricity theft.",
            font=app.fonts["label"]
        ).pack(anchor="w", pady=(GAP, 0))

    @staticmethod
    def _set_text(widget, content):
        content = str(content).replace("\\n", "\n")
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.config(state="disabled")

    def on_data(self, hourly):
        self.anomalies = None
        self.refresh()

    def on_anomalies(self, anomalies):
        self.anomalies = anomalies.copy()
        self.refresh()

    def refresh(self):
        for item in self.table.get_children():
            self.table.delete(item)

        hourly = self.app.state.hourly

        if hourly is None:
            self.summary.config(
                text="No dataset loaded. Load your electricity data to begin."
            )
            self._set_text(
                self.patterns_box,
                "Your consumption patterns will be analysed here."
            )
            self._set_text(
                self.recommendations_box,
                "Recommendations will become available after analysis."
            )
            self._set_text(
                self.explanation,
                "Load a dataset and run anomaly analysis to investigate unusual hours."
            )
            return

        if self.anomalies is None:
            self.summary.config(
                text="Dataset ready. Run anomaly analysis to unlock your insights."
            )
            self._set_text(
                self.patterns_box,
                "Your data is loaded. Recurring patterns will appear after analysis."
            )
            self._set_text(
                self.recommendations_box,
                "Recommended actions will be based on the consumption patterns detected."
            )
            self._set_text(
                self.explanation,
                "No analysis results yet. Run anomaly detection, then select an unusual hour."
            )
            return

        flagged = self.anomalies[
            self.anomalies["is_anomaly"].astype(bool)
        ]
        counts = flagged["severity"].value_counts()

        if flagged.empty:
            self.summary.config(
                text="Analysis complete. No unusual consumption hours were flagged."
            )
        else:
            self.summary.config(
                text=(
                    f"Analysis complete  |  {len(flagged)} unusual hours  |  "
                    f"High: {counts.get('High', 0)}   "
                    f"Medium: {counts.get('Medium', 0)}   "
                    f"Low: {counts.get('Low', 0)}"
                )
            )

        insights = self.app.pipeline.insights

        if insights is not None:
            patterns = insights.detect_patterns(self.anomalies)
            recommendations = insights.generate_recommendations(
                self.anomalies, hourly
            )
        else:
            patterns = []
            recommendations = [
                "The insights module is unavailable. "
                "Please check the application logs."
            ]

        pattern_text = (
            "\\n".join(f"• {item}" for item in patterns)
            if patterns else
            "No recurring patterns were detected in the flagged hours."
        )

        recommendation_text = "\\n\\n".join(
            f"• {item}" for item in recommendations
        )

        self._set_text(self.patterns_box, pattern_text)
        self._set_text(
            self.recommendations_box, recommendation_text
        )

        for when, row in flagged.iterrows():
            self.table.insert(
                "",
                "end",
                iid=pd.Timestamp(when).isoformat(),
                values=(
                    pd.Timestamp(when).strftime("%d %b %Y, %H:%M"),
                    f"{float(row['actual_kw']):.2f}",
                    f"{float(row['usual_kw']):.2f}",
                    row["severity"],
                )
            )

        if flagged.empty:
            explanation_text = (
                "There are no flagged hours to investigate in this test period. "
                "Continue monitoring consumption as new data becomes available."
            )
        else:
            explanation_text = (
                "Select an unusual hour from the table above. "
                "Its actual usage, usual baseline and surrounding context "
                "will be explained here."
            )

        self._set_text(self.explanation, explanation_text)

    def show_explanation(self, event=None):
        selected = self.table.selection()
        if not selected:
            return

        if self.app.pipeline.insights is None:
            self._set_text(
                self.explanation,
                "The insights module could not be loaded."
            )
            return

        when = pd.Timestamp(selected[0])
        try:
            explanation = self.app.pipeline.insights.explain(
                self.anomalies,
                self.app.state.hourly,
                when
            )
            self._set_text(self.explanation, explanation)
        except Exception as exc:
            log.exception("Could not generate anomaly explanation")
            self._set_text(
                self.explanation,
                f"Could not generate this explanation: {exc}"
            )

    def export_report(self):
        if self.anomalies is None:
            messagebox.showinfo(
                "No report available",
                "Please run anomaly analysis before exporting."
            )
            return

        path = filedialog.asksaveasfilename(
            title="Save Consumetrics Report",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="consumetrics_anomaly_report.csv"
        )
        if not path:
            return

        try:
            report = self.anomalies.copy()
            flagged = report["is_anomaly"].astype(bool)

            report["insight"] = ""
            if self.app.pipeline.insights is not None:
                for when in report.index[flagged]:
                    report.at[when, "insight"] = (
                        self.app.pipeline.insights.explain(
                            self.anomalies,
                            self.app.state.hourly,
                            when
                        )
                    )

                patterns = self.app.pipeline.insights.detect_patterns(
                    self.anomalies
                )
            else:
                patterns = []

            report["overall_patterns"] = " | ".join(patterns)
            report["safety_note"] = (
                "Statistical anomaly; not a confirmed appliance fault or theft."
            )

            report.to_csv(path, index_label="datetime")

            messagebox.showinfo(
                "Report exported",
                f"CSV report saved successfully:\n{path}"
            )
        except Exception as exc:
            log.exception("Could not export report")
            messagebox.showerror(
                "Export failed",
                f"Could not save the report:\n{exc}"
            )


# --------------------------------------------------------------------------
# Main application window
# --------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Consumetrics: Electricity Usage Analysis")
        self.geometry("1200x750")
        self.minsize(1000, 650)
        self.configure(bg=THEME["bg"])
        self.fonts = make_fonts(self)
        self.pipeline = Pipeline()
        self.busy = False
        self.state = SimpleNamespace(hourly=None, report=None, valid=False, preprocessed=False,
                                     train=None, test=None, trained=None, anomalies=None)
        self._style()
        self._build_header()
        self._build_status_bar()
        self._build_tabs()
        self.report_callback_exception = self._unhandled
        self.after(100, self.load_bundled)

    # ---- construction ----
    def _style(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        f = self.fonts

        st.configure(".", font=f["body"], background=THEME["bg"],
                     foreground=THEME["text"])
        st.configure("TFrame", background=THEME["bg"])
        st.configure("TButton", font=f["body"], padding=(14, 8),
                     background=THEME["card"], foreground=THEME["text"],
                     bordercolor=THEME["border"])
        st.map("TButton", background=[("active", "#EAF3F0")])

        st.configure("Accent.TButton", background=THEME["accent"],
                     foreground="#FFFFFF", bordercolor=THEME["accent"],
                     padding=(14, 8))
        st.map("Accent.TButton",
               background=[("disabled", THEME["disabled_bg"]),
                           ("active", "#11766F")],
               foreground=[("disabled", "#FFFFFF")])

        st.configure("Treeview", background="#FFFFFF",
                     fieldbackground="#FFFFFF", foreground=THEME["text"],
                     rowheight=30, borderwidth=0, font=f["body"])
        st.configure("Treeview.Heading", background="#EEF4F1",
                     foreground=THEME["text"], font=f["bold"],
                     padding=(9, 8), relief="flat")
        st.map("Treeview",
               background=[("selected", "#DDF0EB")],
               foreground=[("selected", THEME["text"])])

        st.configure(
            "Vertical.TScrollbar",
            background="#D5E2DD",
            troughcolor="#F1F5F3",
            bordercolor="#F1F5F3",
            lightcolor="#D5E2DD",
            darkcolor="#D5E2DD",
            arrowcolor="#718B83",
            arrowsize=10,
            width=10
        )
        st.map(
            "Vertical.TScrollbar",
            background=[("active", "#AFC8BE")]
        )

        st.configure("Horizontal.TProgressbar",
                     troughcolor=THEME["border"],
                     background=THEME["accent"])

    def _build_header(self):
        bar = tk.Frame(self, bg=THEME["card"], height=64,
                       highlightbackground=THEME["border"],
                       highlightthickness=1)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)

        self.header_title = tk.Label(
            bar, text="Overview", font=self.fonts["header"],
            bg=THEME["card"], fg=THEME["text"]
        )
        self.header_title.pack(side="left", padx=22)

        self.demo_badge = tk.Label(
            bar, text="", font=self.fonts["label"],
            bg="#FFF3E8", fg="#A65D35", padx=9, pady=4
        )
        self.demo_badge.pack(side="left", padx=10)

        self.header_info = tk.Label(
            bar, text="No dataset loaded",
            font=self.fonts["label"], bg=THEME["card"],
            fg=THEME["muted"]
        )
        self.header_info.pack(side="right", padx=22)

        if self.pipeline.demo_mode:
            self.demo_badge.config(text="DEMO MODE · SAMPLE RESULTS")

    def _build_status_bar(self):
        bar = tk.Frame(self, bg=THEME["bg"])
        bar.pack(side="bottom", fill="x")
        self.status = tk.Label(bar, text="Ready", font=self.fonts["status"], bg=THEME["bg"],
                               fg=THEME["muted"], anchor="w")
        self.status.pack(side="left", fill="x", expand=True, padx=PAD, pady=4)
        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=180)
        self.progress.pack(side="right", padx=PAD, pady=4)

    def _build_tabs(self):
        self.workspace = tk.Frame(self, bg=THEME["bg"])
        self.workspace.pack(fill="both", expand=True)

        # Light sage sidebar
        self.sidebar = tk.Frame(
            self.workspace, bg="#EDF3F0", width=224
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg="#EDF3F0")
        brand.pack(fill="x", padx=19, pady=(24, 28))

        tk.Label(
            brand, text="C",
            font=(self.fonts["header"][0], 23, "bold"),
            bg=THEME["accent"], fg="#FFFFFF",
            width=2, height=1, padx=2, pady=3
        ).pack(side="left")

        brand_text = tk.Frame(brand, bg="#EDF3F0")
        brand_text.pack(side="left", padx=10)

        tk.Label(
            brand_text, text="consumetrics",
            font=self.fonts["bold"], bg="#EDF3F0",
            fg=THEME["text"]
        ).pack(anchor="w")

        tk.Label(
            brand_text, text="ENERGY INTELLIGENCE",
            font=(self.fonts["label"][0], 7, "bold"),
            bg="#EDF3F0", fg=THEME["muted"]
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            self.sidebar, text="WORKSPACE",
            font=(self.fonts["label"][0], 8, "bold"),
            bg="#EDF3F0", fg=THEME["muted"]
        ).pack(anchor="w", padx=22, pady=(0, 10))

        self.page_area = tk.Frame(self.workspace, bg=THEME["bg"])
        self.page_area.pack(
            side="left", fill="both", expand=True,
            padx=20, pady=18
        )

        # Existing screens are preserved; no backend changes.
        self.data_tab = DataTab(self.page_area, self)
        self.dash_tab = DashboardTab(self.page_area, self)
        from src.appliance_usage import ApplianceUsageTab

        self.extra_tabs = [
            AnomaliesTab(self.page_area, self),
            InsightsReportTab(self.page_area, self),
            PatternsPage(self.page_area, self),
            ApplianceUsageTab(self.page_area, self),
        ]

        self.pages = [
            self.dash_tab,
            self.data_tab,
            self.extra_tabs[0],
            self.extra_tabs[1],
            self.extra_tabs[2],
            self.extra_tabs[3],
        ]

        self.page_titles = [
            "Overview",
            "Data Explorer",
            "Anomaly Detection",
            "Insights & Reports",
            "Patterns",
            "Appliance Usage",
        ]

        navigation = [
            ("⌂", "Overview"),
            ("▤", "Data Explorer"),
            ("◈", "Anomaly Detection"),
            ("▧", "Insights & Reports"),
            ("#", "Patterns"),
            ("▥", "Appliance Usage"),
        ]

        self.nav_buttons = []

        for index, (icon, label) in enumerate(navigation):
            button = tk.Button(
                self.sidebar,
                text=f"  {icon}    {label}",
                anchor="w",
                font=self.fonts["body"],
                relief="flat",
                bd=0,
                bg="#EDF3F0",
                fg=THEME["muted"],
                activebackground="#DDECE6",
                activeforeground=THEME["accent"],
                padx=13,
                pady=12,
                cursor="hand2",
                command=lambda i=index: self.show_page(i),
            )
            button.pack(fill="x", padx=11, pady=3)
            self.nav_buttons.append(button)

            button.bind(
                "<Enter>",
                lambda event, i=index: self._animate_nav_hover(i, True)
            )
            button.bind(
                "<Leave>",
                lambda event, i=index: self._animate_nav_hover(i, False)
            )

        tk.Label(
            self.sidebar,
            text="SMART ENERGY ANALYTICS\\nStatistical insights · Local analysis",
            font=(self.fonts["label"][0], 8),
            bg="#EDF3F0",
            fg=THEME["muted"],
            justify="left",
        ).pack(side="bottom", anchor="w", padx=20, pady=20)

        for page in self.pages:
            page.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.show_page(0)
        self.refresh_all()

    def _animate_nav_hover(self, index, entering):
        """Apply a lightweight animated hover transition to navigation."""
        if index == getattr(self, "current_page", 0):
            return

        start = "#EDF3F0"
        end = "#DFECE7" if entering else "#EDF3F0"

        def rgb(value):
            return tuple(int(value[i:i+2], 16) for i in (1, 3, 5))

        a, b = rgb(start), rgb(end)

        for step in range(1, 7):
            colour = "#" + "".join(
                f"{round(a[j] + (b[j] - a[j]) * step / 6):02X}"
                for j in range(3)
            )
            self.after(
                step * 15,
                lambda c=colour: self.nav_buttons[index].config(bg=c)
            )

    def show_page(self, index):
        self.pages[index].tkraise()
        self.header_title.config(text=self.page_titles[index])

        for i, button in enumerate(self.nav_buttons):
            active = i == index
            button.config(
                bg="#DCEDE7" if active else "#EDF3F0",
                fg=THEME["accent"] if active else THEME["muted"],
                font=(
                    self.fonts["body"][0],
                    self.fonts["body"][1],
                    "bold" if active else "normal",
                ),
            )

        self.current_page = index

    # ---- status helpers ----
    def set_status(self, text):
        self.status.config(text=text)

    def refresh_all(self):
        self.data_tab.refresh_buttons()
        self.dash_tab.refresh_buttons()

    # ---- background tasks (thread + queue + after) ----
    def run_task(self, work, on_done, start_text, done_text, doing):
        """Run work() in a thread. on_done(result) runs on the main thread."""
        if self.busy:
            return
        self.busy = True
        self.set_status(start_text)

        # Lightweight animated loading dots
        loading_job = {"id": None}

        def animate_loading(step=0):
            if not self.busy:
                return
            dots = "." * (step % 3 + 1)
            self.status.config(text=f"{start_text}{dots}")
            loading_job["id"] = self.after(
                350, animate_loading, step + 1
            )

        animate_loading()

        self.progress.config(mode="indeterminate")
        self.progress.start(12)
        self.refresh_all()
        q = queue.Queue()

        def worker():
            try:
                q.put(("ok", work()))
            except Exception as exc:          # sent to the main thread, never shown raw
                if isinstance(exc, UserError):
                    log.warning("Task failed: %s (%s)", doing, exc)
                else:
                    log.exception("Task failed: %s", doing)
                q.put(("error", exc))

        def check():
            try:
                kind, payload = q.get_nowait()
            except queue.Empty:
                self.after(100, check)         # look again in 100 ms
                return
            if loading_job["id"] is not None:
                self.after_cancel(loading_job["id"])
                loading_job["id"] = None

            self.progress.stop()
            self.progress.config(mode="determinate", value=0)
            self.busy = False
            if kind == "ok":
                try:
                    on_done(payload)
                    self.set_status(done_text)
                except Exception as exc:
                    log.exception("Updating the screen failed: %s", doing)
                    self.show_error(exc, doing)
            else:
                self.show_error(payload, doing)
            self.refresh_all()

        threading.Thread(target=worker, daemon=True).start()
        self.after(100, check)

    def show_error(self, exc, doing):
        self.set_status("Something went wrong. See the message.")
        if isinstance(exc, UserError):
            message = str(exc)
        else:
            message = (f"Something went wrong while {doing}. Please check your data and try "
                       f"again.\n\nDetails: {exc}")
        messagebox.showerror("Consumetrics", message)

    def _unhandled(self, exc_type, exc, tb):
        log.error("Unhandled error", exc_info=(exc_type, exc, tb))
        self.show_error(exc, "doing that")

    # ---- actions called by the tabs ----
    def load_bundled(self):
        self.load_dataset(self.pipeline.default_data_path(), bundled=True)

    def load_dataset(self, path, bundled):
        def work():
            return self.pipeline.load_hourly(path)

        def done(result):
            hourly, report = result
            s = self.state
            s.hourly, s.report, s.valid = hourly, report, hourly is not None
            s.preprocessed, s.train, s.test, s.trained, s.anomalies = False, None, None, None, None
            self.data_tab.show_validation(Path(path).name, report, bundled)
            if s.valid:
                self.header_info.config(
                    text=f"{Path(path).name}   |   {report['start']:%d %b %Y} to {report['end']:%d %b %Y}")
                self.set_status("Data loaded and valid. Run preprocessing next.")
            else:
                self.header_info.config(text=f"{Path(path).name}   |   not usable")
            self.dash_tab.refresh()
            for tab in self.extra_tabs:
                if hasattr(tab, "on_data") and s.valid:
                    tab.on_data(s.hourly)

        self.run_task(work, done, "Loading data...", "Data loaded.", "loading the data")

    def run_preprocessing(self):
        s = self.state
        if not s.valid:
            return

        def work():
            return self.pipeline.split(s.hourly)

        def done(result):
            s.train, s.test = result
            if len(s.train) == 0 or len(s.test) == 0:
                raise UserError("The data could not be split into training and test months.")
            s.preprocessed = True
            self.data_tab.show_split(s.train, s.test)
            self.dash_tab.refresh()

        self.run_task(work, done, "Running preprocessing...", "Preprocessing done.",
                      "preparing the data")

    def train_model(self):
        s = self.state
        if not s.preprocessed:
            return

        def work():
            return self.pipeline.train(s.hourly, s.train)

        def done(trained):
            s.trained = trained

        self.run_task(work, done, "Training model...", "Model trained.", "training the model")

    def analyze_test_month(self):
        s = self.state
        if s.trained is None:
            return

        def work():
            anoms = self.pipeline.analyze(s.hourly, s.test, s.trained)
            missing = [c for c in ANOMALY_COLUMNS if c not in anoms.columns]
            if missing:
                raise UserError("The analysis result is missing columns: " + ", ".join(missing))
            return anoms

        def done(anoms):
            s.anomalies = anoms
            self.dash_tab.refresh()
            for tab in self.extra_tabs:
                if hasattr(tab, "on_anomalies"):
                    tab.on_anomalies(anoms)

        self.run_task(work, done, "Analyzing the test month...", "Analysis finished.",
                      "analyzing the test month")


class PatternsPage(tk.Frame):
    """Wraps Aiman's PatternsTab (four charts) so it fits the app's page system."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=THEME["bg"])
        self.app = app
        self.inner = None
        self.message = tk.Label(self, text="Load data to see usage patterns.",
                                bg=THEME["bg"], fg=THEME["muted"])
        self.message.pack(expand=True)

    def on_data(self, hourly):
        try:
            src_dir = str(ROOT / "src")
            if src_dir not in sys.path:
                sys.path.insert(0, src_dir)
            from patterns_tab import PatternsTab
            if self.inner is None:
                self.inner = PatternsTab(self)
                self.inner.pack(fill="both", expand=True, padx=PAD, pady=PAD)
                self.message.destroy()
            self.inner.load(hourly)
        except Exception as exc:                 # never crash the app for this tab
            log.warning("Patterns tab could not load: %s", exc)
            if self.inner is None:
                self.message.config(text="Patterns are not available: " + str(exc))

    def refresh(self):
        pass


def run():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    App().mainloop()


if __name__ == "__main__":
    run()
