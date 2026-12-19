import sys
sys.path.append("src")
import tkinter as tk
import pandas as pd
from anomalies_tab import AnomaliesTab

hourly = pd.read_csv("data/dummy/dummy_hourly.csv",
                     index_col="datetime", parse_dates=True)
anoms = pd.read_csv("data/dummy/dummy_anomalies.csv",
                    index_col="datetime", parse_dates=True)

# Stand-in for the Lead's baseline: average of May-Aug per weekday+hour
train = hourly.loc[:"2024-08-31"]
usual = train["usage_kw"].groupby(
    [train.index.dayofweek, train.index.hour]).mean()

table = anoms.copy()
table["actual_kw"] = hourly.loc[table.index, "usage_kw"]
table["usual_kw"] = [usual[(d, h)] for d, h in
                     zip(table.index.dayofweek, table.index.hour)]

root = tk.Tk()
root.title("Anomalies tab test (FAKE data)")
root.geometry("850x330+0+0")
tab = AnomaliesTab(root)
tab.pack(fill="both", expand=True)
tab.load(table)
root.mainloop()
