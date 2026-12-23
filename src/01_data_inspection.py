
from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)

print("=" * 60)
print("ZIP PTO NIGHT OWL - DATA QUALITY INSPECTION")
print("=" * 60)

files = sorted(RAW.glob("*.csv"))

if not files:
    raise FileNotFoundError("No CSV files found in data/raw")

summary = []

for file in files:
    df = pd.read_csv(file)

    print(f"\nDATASET: {file.name}")
    print("-" * 60)
    print(f"Total rows: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Duplicate rows: {df.duplicated().sum():,}")

    print("\nCOLUMN TYPES:")
    print(df.dtypes)

    print("\nMISSING VALUES:")
    print(df.isnull().sum())

    summary.append({
        "dataset": file.name,
        "rows": len(df),
        "columns": len(df.columns),
        "duplicates": int(df.duplicated().sum()),
        "missing_values": int(df.isnull().sum().sum())
    })

# Save data quality summary
audit = pd.DataFrame(summary)
audit.to_csv(OUTPUT / "initial_data_audit.csv", index=False)

print("\nDATASET SUMMARY")
print(audit.to_string(index=False))

# Read business cost rules
print("\nCOST SHEET")
with open(RAW / "cost_sheet.json", encoding="utf-8") as file:
    costs = json.load(file)
    print(json.dumps(costs, indent=4))

# Read dataset documentation
print("\nDATASET DOCUMENTATION")
print((RAW / "README.md").read_text(encoding="utf-8"))

print("\nDATA INSPECTION COMPLETED SUCCESSFULLY")
