"""Phase 9: Automated system tests. Run: python tests/test_project.py"""
from pathlib import Path
import sqlite3
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
DB_FILE = BASE_DIR / "database" / "retail.db"
DOCS_DIR = BASE_DIR / "docs"

results = []


def check(name, passed, detail=""):
    results.append({"test": name, "result": "PASS" if passed else "FAIL", "detail": detail})
    print(f"{'PASS' if passed else 'FAIL'}  {name}  {detail}")


def scalar(conn, sql):
    return conn.execute(sql).fetchone()[0]


def main():
    if not DB_FILE.exists():
        print("retail.db not found. Run Phase 4 first.")
        return
    conn = sqlite3.connect(DB_FILE)

    # 1. Database connection and structure
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
    needed = {"customers", "products", "invoices", "transactions", "v_sales", "weekly_sales",
              "forecast_test", "forecast_future", "model_metrics", "cleaning_summary", "fx_rates"}
    check("Database has all required tables", needed <= tables, f"missing: {sorted(needed - tables)}")
    check("SQLite integrity check", scalar(conn, "PRAGMA integrity_check") == "ok")
    check("No foreign key errors", len(conn.execute("PRAGMA foreign_key_check").fetchall()) == 0)
    check("Transactions row count", scalar(conn, "SELECT COUNT(*) FROM transactions") == 1044848)
    check("No duplicate transaction IDs",
          scalar(conn, "SELECT COUNT(*) - COUNT(DISTINCT transaction_id) FROM transactions") == 0)

    # 2. KPI validation: SQL result must equal the dashboard's pandas calculation
    from src.dashboard_utils import kpis
    query = """SELECT invoice, total_sales, transaction_status, customer_id, country
               FROM v_sales WHERE item_type = 'Product'
               AND transaction_status IN ('Sale', 'Cancellation/Return')"""
    df = pd.read_sql_query(query, conn)
    k = kpis(df)
    sql_gross = scalar(conn, """SELECT SUM(total_sales) FROM v_sales WHERE item_type='Product'
                                AND transaction_status='Sale'""")
    sql_net = scalar(conn, """SELECT SUM(total_sales) FROM v_sales WHERE item_type='Product'
                              AND transaction_status IN ('Sale','Cancellation/Return')""")
    sql_orders = scalar(conn, """SELECT COUNT(DISTINCT invoice) FROM v_sales WHERE item_type='Product'
                                 AND transaction_status='Sale'""")
    check("Gross sales matches SQL", abs(k["gross"] - sql_gross) < 0.01, f"{k['gross']:,.2f}")
    check("Net sales matches SQL", abs(k["net"] - sql_net) < 0.01, f"{k['net']:,.2f}")
    check("Orders match SQL", k["orders"] == sql_orders, f"{k['orders']:,}")
    check("Net = Gross + Cancellations", abs(k["net"] - (k["gross"] + k["cancelled"])) < 0.01)
    check("Average order value = Gross / Orders", abs(k["aov"] - k["gross"] / k["orders"]) < 0.01,
          f"{k['aov']:,.2f}")
    check("Gross sales equals Phase 3 result", abs(k["gross"] - 19700954.44) < 0.01)

    # 3. Filter tests
    france = kpis(df[df["country"] == "France"])
    sql_france = scalar(conn, """SELECT SUM(total_sales) FROM v_sales WHERE item_type='Product'
        AND transaction_status IN ('Sale','Cancellation/Return') AND country='France'""")
    check("Country filter (France) matches SQL", abs(france["net"] - sql_france) < 0.01,
          f"{france['net']:,.2f}")
    parts = sum(kpis(df[df["country"] == c])["net"] for c in df["country"].unique())
    check("Sum of all countries equals total net sales", abs(parts - k["net"]) < 0.01)

    # 4. Forecast validation
    weekly = pd.read_sql_query("SELECT * FROM weekly_sales", conn, parse_dates=["week"])
    test = pd.read_sql_query("SELECT * FROM forecast_test", conn, parse_dates=["week"])
    metrics = pd.read_sql_query("SELECT * FROM model_metrics", conn)
    future = pd.read_sql_query("SELECT * FROM forecast_future", conn, parse_dates=["week"])
    train_end = weekly["week"].iloc[-len(test) - 1]
    check("Chronological split (test after training)", test["week"].min() > train_end)
    check("Future forecast starts after the last actual week", future["week"].min() > weekly["week"].max())
    check("Test period is 13 weeks", len(test) == 13)
    validation = metrics[metrics["stage"] == "Validation"].sort_values("MAE")
    check("Selected model has the lowest validation MAE",
          validation.iloc[0]["model"] == future["model"].iloc[0], future["model"].iloc[0])
    selected = future["model"].iloc[0]
    recomputed = (test["actual"] - test[selected]).abs().mean()
    stored = metrics[(metrics["stage"] == "Test") & (metrics["model"] == selected)]["MAE"].iloc[0]
    check("Stored test MAE matches recalculation", abs(recomputed - stored) < 1, f"{stored:,.2f}")
    naive = metrics[(metrics["stage"] == "Test") & (metrics["model"] == "Naive (baseline)")]["MAE"].iloc[0]
    check("Selected model beats the Naive baseline", stored < naive, f"{stored:,.0f} vs {naive:,.0f}")

    # 5. API data
    if "fx_rates" in tables:
        fx = pd.read_sql_query("SELECT * FROM fx_rates", conn)
        check("Exchange rates cover the dataset period",
              fx["rate_date"].min() <= "2009-12-04" and fx["rate_date"].max() >= "2011-12-08",
              f"{fx['rate_date'].min()} to {fx['rate_date'].max()}")
        check("Exchange rates are positive", bool((fx[["EUR", "MYR", "USD"]] > 0).all().all()))
    conn.close()

    # 6. Project files
    for name in ["requirements.txt", "README.md", "app.py"] + [f"pages/{p}" for p in [
            "1_executive_overview.py", "2_sales_analysis.py", "3_product_analysis.py",
            "4_customer_analysis.py", "5_country_analysis.py", "6_sales_forecasting.py",
            "7_data_quality_insights.py"]]:
        check(f"File exists: {name}", (BASE_DIR / name).exists())

    table = pd.DataFrame(results)
    DOCS_DIR.mkdir(exist_ok=True)
    table.to_csv(DOCS_DIR / "test_results.csv", index=False)
    failed = (table["result"] == "FAIL").sum()
    print(f"\n{len(table) - failed} passed, {failed} failed. Saved to docs/test_results.csv")


if __name__ == "__main__":
    main()