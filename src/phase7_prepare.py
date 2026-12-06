"""Phase 7: Copy the cleaning summary into SQLite3 for the dashboard."""
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "database" / "retail.db"
SUMMARY_FILE = BASE_DIR / "docs" / "cleaning_before_after.csv"

if not DB_FILE.exists() or not SUMMARY_FILE.exists():
    raise SystemExit("Run Phases 3 and 4 first.")

conn = sqlite3.connect(DB_FILE)
pd.read_csv(SUMMARY_FILE).to_sql("cleaning_summary", conn, if_exists="replace", index=False)
tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
conn.close()

missing = {"weekly_sales", "forecast_test", "forecast_future", "model_metrics"} - set(tables)
if missing:
    print(f"Missing forecast tables: {missing}. Run Phase 6.")
else:
    print("Dashboard tables are ready.")