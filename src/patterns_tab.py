"""Patterns tab (Aiman): four charts in a 2x2 grid. No ML here."""
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from visualization import (plot_hourly_profile, plot_weekday_profile,
                           plot_daily_totals, plot_ac_share)


class PatternsTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        for i in range(2):
            self.columnconfigure(i, weight=1, uniform="col")
            self.rowconfigure(i, weight=1, uniform="row")
        self.cells = []
        for i in range(4):
            cell = ttk.Frame(self)
            cell.grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
            self.cells.append(cell)

    def load(self, hourly):
        """hourly: DataFrame with usage_kw, ac_kw, kitchen_kw."""
        charts = [plot_hourly_profile, plot_weekday_profile,
                  plot_daily_totals, plot_ac_share]
        for cell, make_chart in zip(self.cells, charts):
            for widget in cell.winfo_children():
                widget.destroy()
            fig = make_chart(hourly)               # backend returns a Figure
            fig.set_layout_engine("tight")         # fit labels in a small cell
            canvas = FigureCanvasTkAgg(fig, master=cell)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
