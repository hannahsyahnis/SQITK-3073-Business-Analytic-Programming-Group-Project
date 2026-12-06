"""Phase 4: Build and verify the SQLite3 database."""
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "processed" / "cleaned_data.csv"
DB_FILE = BASE_DIR / "database" / "retail.db"
DOCS_DIR = BASE_DIR / "docs"

SCHEMA = """
CREATE TABLE customers (
    customer_id      INTEGER PRIMARY KEY,
    primary_country  TEXT NOT NULL
);
CREATE TABLE products (
    stock_code    TEXT PRIMARY KEY,
    product_name  TEXT NOT NULL,
    item_type     TEXT NOT NULL
);
CREATE TABLE invoices (
    invoice      TEXT PRIMARY KEY,
    customer_id  INTEGER,
    country      TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
);
CREATE TABLE transactions (
    transaction_id      INTEGER PRIMARY KEY,
    invoice             TEXT NOT NULL,
    stock_code          TEXT NOT NULL,
    description         TEXT,
    quantity            INTEGER NOT NULL,
    price               REAL NOT NULL,
    total_sales         REAL NOT NULL,
    invoice_date        TEXT NOT NULL,
    year                INTEGER NOT NULL,
    month               INTEGER NOT NULL,
    day                 INTEGER NOT NULL,
    day_of_week         TEXT NOT NULL,
    hour                INTEGER NOT NULL,
    transaction_status  TEXT NOT NULL,
    is_repeated_row     INTEGER NOT NULL,
    source_sheet        TEXT NOT NULL,
    FOREIGN KEY (invoice) REFERENCES invoices (invoice),
    FOREIGN KEY (stock_code) REFERENCES products (stock_code)
);
"""

# Created after the import so that loading is faster
INDEXES = """
CREATE INDEX idx_trans_invoice ON transactions (invoice);
CREATE INDEX idx_trans_product ON transactions (stock_code);
CREATE INDEX idx_trans_period ON transactions (year, month);
CREATE INDEX idx_inv_customer ON invoices (customer_id);

CREATE VIEW v_sales AS
SELECT t.*, p.product_name, p.item_type, i.customer_id, i.country
FROM transactions t
JOIN invoices i ON t.invoice = i.invoice
JOIN products p ON t.stock_code = p.stock_code;
"""

PRODUCT_SALE = "item_type = 'Product' AND transaction_status = 'Sale'"

QUERIES = {
    "Sales summary": """
        SELECT
          ROUND(SUM(CASE WHEN transaction_status = 'Sale' THEN total_sales ELSE 0 END), 2) AS gross_sales,
          ROUND(SUM(total_sales), 2) AS net_sales,
          COUNT(DISTINCT CASE WHEN transaction_status = 'Sale' THEN invoice END) AS orders,
          COUNT(DISTINCT CASE WHEN transaction_status = 'Sale' THEN customer_id END) AS customers
        FROM v_sales
        WHERE item_type = 'Product'
          AND transaction_status IN ('Sale', 'Cancellation/Return')""",
    "Yearly gross sales": f"""
        SELECT year, ROUND(SUM(total_sales), 2) AS gross_sales
        FROM v_sales WHERE {PRODUCT_SALE}
        GROUP BY year ORDER BY year""",
    "Top 5 products by revenue": f"""
        SELECT stock_code, product_name, SUM(quantity) AS units,
               ROUND(SUM(total_sales), 2) AS gross_sales
        FROM v_sales WHERE {PRODUCT_SALE}
        GROUP BY stock_code, product_name ORDER BY gross_sales DESC LIMIT 5""",
    "Top 5 countries by revenue": f"""
        SELECT country, ROUND(SUM(total_sales), 2) AS gross_sales
        FROM v_sales WHERE {PRODUCT_SALE}
        GROUP BY country ORDER BY gross_sales DESC LIMIT 5""",
}


def prepare_tables(df):
    """Split the cleaned data into four related tables."""
    customers = (df.dropna(subset=["customer_id"])
                 .groupby(["customer_id", "country"]).size().reset_index(name="n")
                 .sort_values(["customer_id", "n", "country"], ascending=[True, False, True])
                 .drop_duplicates("customer_id")[["customer_id", "country"]]
                 .rename(columns={"country": "primary_country"}))
    products = df.drop_duplicates("stock_code")[["stock_code", "product_name", "item_type"]]
    invoices = df.drop_duplicates("invoice")[["invoice", "customer_id", "country"]]
    transactions = df[[
        "invoice", "stock_code", "description", "quantity", "price", "total_sales",
        "invoice_date", "year", "month", "day", "day_of_week", "hour",
        "transaction_status", "is_repeated_row", "source_sheet"]].copy()
    transactions.insert(0, "transaction_id", range(1, len(transactions) + 1))
    return {"customers": customers, "products": products,
            "invoices": invoices, "transactions": transactions}


def main():
    if not INPUT_FILE.exists():
        print("cleaned_data.csv not found. Run Phase 3 first.")
        return
    DB_FILE.parent.mkdir(exist_ok=True)
    DOCS_DIR.mkdir(exist_ok=True)

    print("Loading cleaned data...")
    df = pd.read_csv(
        INPUT_FILE,
        dtype={"invoice": str, "stock_code": str, "description": str,
               "product_name": str, "customer_id": "Int64"},
        keep_default_na=False, na_values={"customer_id": [""]},
    )
    tables = prepare_tables(df)

    DB_FILE.unlink(missing_ok=True)  # rebuild from scratch each run
    conn = sqlite3.connect(DB_FILE)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        for name, table in tables.items():
            print(f"  Importing {name}: {len(table):,} rows")
            table.to_sql(name, conn, if_exists="append", index=False, chunksize=50000)
        conn.executescript(INDEXES)
        conn.commit()

        print("\nINTEGRITY CHECKS")
        db_rows = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        view_rows = conn.execute("SELECT COUNT(*) FROM v_sales").fetchone()[0]
        db_total = conn.execute("SELECT SUM(total_sales) FROM transactions").fetchone()[0]
        fk_errors = len(conn.execute("PRAGMA foreign_key_check").fetchall())
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        checks = {
            "Row count matches CSV": db_rows == len(df),
            "View row count matches": view_rows == len(df),
            "Total value matches CSV": abs(db_total - df["total_sales"].sum()) < 0.01,
            "No foreign key errors": fk_errors == 0,
            "SQLite integrity check": integrity == "ok",
        }
        for label, passed in checks.items():
            print(f"  {label:<28}: {'PASS' if passed else 'FAIL'}")

        for title, sql in QUERIES.items():
            result = pd.read_sql_query(sql, conn)
            print(f"\n{title.upper()}")
            print(result.to_string(index=False))
            result.to_csv(DOCS_DIR / f"sql_{title.lower().replace(' ', '_')}.csv", index=False)
    finally:
        conn.close()

    if all(checks.values()):
        print("\nPhase 4 completed successfully.")
    else:
        print("\nSome checks failed. Please review.")


if __name__ == "__main__":
    main()