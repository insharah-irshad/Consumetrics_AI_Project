"""Manual check for insights. Run from the project root:
python3 tools/check_insights.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import explain_anomaly, find_patterns, load_data, run_analysis

hourly, _ = load_data("data/house31_hourly.csv")
result = run_analysis(hourly)

print("PATTERNS")
for p in find_patterns(result):
    print(" -", p)

flagged = result["table"][result["table"]["is_anomaly"]]
for when in (flagged.index[0], flagged.index[3]):
    print("\n" + "-" * 60)
    print(explain_anomaly(result, when))
