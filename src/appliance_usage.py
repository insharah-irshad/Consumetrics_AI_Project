import threading
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

BG, CARD = "#F6F8F7", "#FFFFFF"
TEXT, MUTED, ACCENT = "#243746", "#7B8B8A", "#168C83"
RAW_FILE = Path(__file__).resolve().parent.parent / "data" / "karachi_House31.csv"

COLUMNS = {
    "Bedroom AC 1": "BR_1_AC (kW)",
    "Bedroom AC 2": "BR_2_AC (kW)",
    "Bedroom AC 3": "BR_3_AC (kW)",
    "Kitchen": "Kitchen (kW)",
}
TOTAL = "Usage (kW)"


class ApplianceUsageTab(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.daily = None
        self.loading = False
        self.cards = {}

        tk.Label(self, text="Appliance Usage", font=("Arial", 19, "bold"),
                 bg=BG, fg=TEXT).pack(anchor="w", padx=18, pady=(16, 3))
        tk.Label(self, text="Explore household electricity usage for a selected day.",
                 bg=BG, fg=MUTED).pack(anchor="w", padx=18)

        controls = tk.Frame(self, bg=BG)
        controls.pack(fill="x", padx=18, pady=14)
        tk.Label(controls, text="Select day:", bg=BG, fg=TEXT).pack(side="left")
        self.day_var = tk.StringVar()
        self.day_box = ttk.Combobox(controls, textvariable=self.day_var,
                                    state="readonly", width=18)
        self.day_box.pack(side="left", padx=10)
        self.day_box.bind("<<ComboboxSelected>>", self.show_day)
        self.status = tk.Label(controls, text="Loading readings...",
                               bg=BG, fg=MUTED)
        self.status.pack(side="left", padx=8)

        total_card = self.card(self, "Total household usage")
        total_card.pack(fill="x", padx=18, pady=(0, 10))
        self.total_value = tk.Label(total_card, text="— kWh", bg=CARD,
                                    fg=ACCENT, font=("Arial", 22, "bold"))
        self.total_value.pack(anchor="w", padx=15, pady=(0, 12))

        grid = tk.Frame(self, bg=BG)
        grid.pack(fill="x", padx=18)
        for name in COLUMNS:
            card = self.card(grid, name)
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
            value = tk.Label(card, text="— kWh", bg=CARD, fg=TEXT,
                             font=("Arial", 15, "bold"))
            value.pack(anchor="w", padx=12, pady=(0, 12))
            self.cards[name] = value

        chart = tk.Frame(self, bg=CARD, highlightbackground="#E5EBE8",
                         highlightthickness=1)
        chart.pack(fill="both", expand=True, padx=18, pady=12)
        tk.Label(chart, text="Daily appliance energy", bg=CARD, fg=TEXT,
                 font=("Arial", 12, "bold")).pack(anchor="w", padx=12, pady=8)
        self.fig = Figure(figsize=(7, 3), dpi=90, tight_layout=True)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        tk.Label(
            self,
            text="Only three bedroom ACs and Kitchen are separately measured. "
                 "Bulbs, fans, TV and refrigerator readings are not available. "
                 "These are historical readings, not live meter data.",
            bg=BG, fg=MUTED, wraplength=900, justify="left"
        ).pack(anchor="w", padx=18, pady=10)

    def card(self, parent, title):
        frame = tk.Frame(parent, bg=CARD, highlightbackground="#E5EBE8",
                         highlightthickness=1)
        tk.Label(frame, text=title, bg=CARD, fg=MUTED,
                 font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(10, 3))
        return frame

    def on_data(self, hourly):
        if self.loading or self.daily is not None:
            return
        self.loading = True

        def load():
            try:
                cols = ["datetime", TOTAL, *COLUMNS.values()]
                raw = pd.read_csv(RAW_FILE, usecols=cols)
                raw["datetime"] = pd.to_datetime(
                    raw["datetime"], format="mixed", errors="coerce"
                )
                raw = raw.dropna(subset=["datetime"]).set_index("datetime").sort_index()
                raw = raw.loc["2024-05-01":"2024-09-30 23:59:59"]
                grouped = raw.resample("D").agg({
                    c: ["sum", "count"] for c in cols[1:]
                })
                daily = pd.DataFrame(index=grouped.index)
                for col in cols[1:]:
                    daily[col] = grouped[(col, "sum")] / 60
                    daily[col + "_count"] = grouped[(col, "count")]
                self.after(0, lambda: self.loaded(daily, None))
            except Exception as exc:
                self.after(0, lambda err=str(exc): self.loaded(None, err))

        threading.Thread(target=load, daemon=True).start()

    def loaded(self, daily, error):
        self.loading = False
        if error:
            self.status.config(text="Data loading failed: " + error)
            return
        self.daily = daily
        dates = [d.strftime("%Y-%m-%d") for d in daily.index]
        self.day_box["values"] = dates
        if dates:
            self.day_var.set(dates[-1])
            self.render(daily.index[-1])

    def show_day(self, event=None):
        if self.daily is not None and self.day_var.get():
            self.render(pd.Timestamp(self.day_var.get()))

    def render(self, day):
        row = self.daily.loc[day]
        self.total_value.config(text=f"{row[TOTAL]:.2f} kWh")
        labels, values = [], []

        for name, col in COLUMNS.items():
            count = int(row[col + "_count"])
            value = row[col]
            self.cards[name].config(
                text=f"{value:.3f} kWh" if count else "No reading"
            )
            labels.append(name)
            values.append(value)

        self.ax.clear()
        self.ax.bar(labels, values)
        self.ax.set_ylabel("Energy (kWh)")
        self.ax.set_title(day.strftime("%d %B %Y"))
        self.ax.tick_params(axis="x", labelrotation=12)
        self.ax.grid(axis="y", alpha=0.2)
        self.canvas.draw_idle()

        counts = [int(row[c + "_count"]) for c in [TOTAL, *COLUMNS.values()]]
        self.status.config(
            text="Incomplete readings for this day" if any(n < 1440 for n in counts)
            else "Complete minute-level readings"
        )
