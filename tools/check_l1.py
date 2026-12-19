"""Quick manual check for Step L1. Run from the project root:
python3 tools/check_l1.py data/karachi_House31.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data_processing import load_raw, validate

df = load_raw(sys.argv[1])
print(df.head(3))
print()
for key, value in validate(df).items():
    print(f"{key}: {value}")
