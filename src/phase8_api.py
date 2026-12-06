"""Phase 8: Download historical exchange rates and store them in SQLite3."""
from pathlib import Path
import sqlite3
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "database" / "retail.db"
# Frankfurter API: free, no API key. Period matches the dataset.
URL = "https://api.frankfurter.dev/v1/2009-12-01..2011-12-09"
PARAMS = {"base": "GBP", "symbols": "EUR,MYR,USD"}


def fetch_rates():
    response = requests.get(URL, params=PARAMS, timeout=30)
    response.raise_for_status()  # stop if the API returns an error
    rates = pd.DataFrame.from_dict(response.json()["rates"], orient="index")
    return rates.rename_axis("rate_date").reset_index().sort_values("rate_date")


def main():
    if not DB_FILE.exists():
        print("retail.db not found. Run Phase 4 first.")
        return
    try:
        rates = fetch_rates()
    except (requests.RequestException, KeyError, ValueError) as error:
        print(f"Could not get exchange rates: {error}")
        return

    conn = sqlite3.connect(DB_FILE)
    rates.to_sql("fx_rates", conn, if_exists="replace", index=False)
    conn.close()
    rates.to_csv(BASE_DIR / "docs" / "fx_rates.csv", index=False)

    print(f"Rates saved: {len(rates)} days")
    print(f"Period: {rates['rate_date'].iloc[0]} to {rates['rate_date'].iloc[-1]}")
    print(rates.head(3).to_string(index=False))
    print("\nPhase 8 completed successfully.")


if __name__ == "__main__":
    main()