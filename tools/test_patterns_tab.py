import sys
sys.path.append("src")
import tkinter as tk
import pandas as pd
from patterns_tab import PatternsTab

hourly = pd.read_csv("data/house31_hourly.csv",
                     index_col="datetime", parse_dates=True)

root = tk.Tk()
root.title("Patterns tab test (REAL House 31 data)")
root.geometry("1100x650+0+0")
tab = PatternsTab(root)
tab.pack(fill="both", expand=True)
tab.load(hourly)
root.mainloop()
