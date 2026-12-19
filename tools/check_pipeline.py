"""Manual check for the pipeline. Run from the project root:
python3 tools/check_pipeline.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import load_data, run_analysis, summary

hourly, report = load_data("data/house31_hourly.csv")
print("Load report:", report)

result = run_analysis(hourly)
table = result["table"]
print("\nTable columns:", list(table.columns))
print("Table rows (September hours):", len(table))
print("\nFlagged hours:")
print(table[table["is_anomaly"]].round(2))

print("\nDashboard summary:", {k: round(v, 2) if isinstance(v, float) else v
                              for k, v in summary(hourly, table).items()})

# The raw minute file must work too
hourly2, report2 = load_data("data/karachi_House31.csv")
print("\nRaw file load report type:", report2["type"], "| hourly shape:", hourly2.shape)
