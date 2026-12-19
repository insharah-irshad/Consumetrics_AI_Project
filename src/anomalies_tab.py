"""Anomalies tab (Aiman). It only DISPLAYS a ready DataFrame: no ML here."""
import tkinter as tk
from tkinter import ttk

SEVERITY_COLORS = {            # DESIGN.md section 4: (background, text)
    "Low": ("#E0A800", "black"),
    "Medium": ("#E67E22", "white"),
    "High": ("#D64545", "white"),
}


class AnomaliesTab(ttk.Frame):
    COLUMNS = ("time", "actual", "usual", "score", "severity")

    def __init__(self, parent):
        super().__init__(parent)

        self.tree = ttk.Treeview(self, columns=self.COLUMNS,
                                 show="headings", height=8)
        headings = ("Date/time", "Actual kW", "Usual kW", "Score", "Severity")
        for col, text in zip(self.COLUMNS, headings):
            self.tree.heading(col, text=text)
            self.tree.column(col, width=140, anchor="center")
        for sev, (bg, fg) in SEVERITY_COLORS.items():
            self.tree.tag_configure(sev, background=bg, foreground=fg)

        scroll = ttk.Scrollbar(self, orient="vertical",
                               command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        scroll.grid(row=0, column=1, sticky="ns", pady=12)

        self.detail = ttk.Label(self, text="Select a row to see details.",
                                wraplength=700, justify="left")
        self.detail.grid(row=1, column=0, columnspan=2, sticky="w",
                         padx=12, pady=(0, 12))

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def load(self, table):
        """table: DataFrame with actual_kw, usual_kw, score, is_anomaly,
        severity and a datetime index."""
        self.tree.delete(*self.tree.get_children())
        flagged = table[table["is_anomaly"]]
        if flagged.empty:
            self.detail.config(text="No anomalies found in this period.")
            return
        for when, row in flagged.iterrows():
            values = (when.strftime("%Y-%m-%d %H:%M"),
                      f"{row['actual_kw']:.2f}", f"{row['usual_kw']:.2f}",
                      f"{row['score']:.2f}", row["severity"])
            self.tree.insert("", "end", values=values,
                             tags=(row["severity"],))
        self.detail.config(text="Select a row to see details.")

    def on_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        when = self.tree.item(selected[0], "values")[0]
        # Placeholder until the Lead delivers the insight card function.
        self.detail.config(
            text=f"Insight for {when} will appear here. "
                 "This is a statistical anomaly, not a confirmed "
                 "appliance fault or electricity theft.")
