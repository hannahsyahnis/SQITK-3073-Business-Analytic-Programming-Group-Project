"""Phase 4: Confirm that Streamlit can read the SQLite database."""
from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st

DB_FILE = Path(__file__).resolve().parent.parent / "database" / "retail.db"

st.title("Database Connection Test")

if not DB_FILE.exists():
    st.error("retail.db not found. Run src/phase4_database.py first.")
    st.stop()

conn = sqlite3.connect(DB_FILE)
result = pd.read_sql_query(
    """SELECT year, ROUND(SUM(total_sales), 2) AS gross_sales
       FROM v_sales
       WHERE item_type = 'Product' AND transaction_status = 'Sale'
       GROUP BY year ORDER BY year""",
    conn,
)
conn.close()

st.success("Connected to SQLite3 successfully.")
st.dataframe(result, hide_index=True)
st.metric("Total gross product sales (GBP)", f"{result['gross_sales'].sum():,.2f}")