import plotly.express as px
import streamlit as st
from src.dashboard_utils import get_data, monthly_net, plot, query, split, table

st.title("Data Quality and Business Insights")

st.subheader("Data Cleaning Summary (full dataset)")
table(query("SELECT * FROM cleaning_summary"))
status = query("""SELECT t.transaction_status, p.item_type, COUNT(*) AS rows,
                         ROUND(SUM(t.total_sales), 2) AS value_gbp
                  FROM transactions t JOIN products p ON t.stock_code = p.stock_code
                  GROUP BY t.transaction_status, p.item_type""")
table(status)

st.subheader("Cancellation and Return Analysis (follows filters)")
data = get_data()
sales, returns = split(data)
gross = sales["total_sales"].sum()
cancelled = -returns["total_sales"].sum()
cols = st.columns(3)
cols[0].metric("Cancelled / Returned Value", f"£{cancelled:,.0f}")
cols[1].metric("Rate against Gross Sales", f"{cancelled / gross:.2%}" if gross else "n/a")
cols[2].metric("Cancellation Invoices", f"{returns['invoice'].nunique():,}")
if not returns.empty:
    month = monthly_net(returns)
    month["value"] = -month["net_sales"]
    plot(px.bar(month, x="period", y="value", title="Cancelled / Returned Value by Month",
                labels={"period": "Month", "value": "GBP"}))
    top = returns.groupby("product_name")["total_sales"].sum().nsmallest(10)
    table((-top).round(2).rename("returned_value").reset_index())

st.subheader("Key Business Findings (full dataset)")
st.markdown("""
- Net product sales for 1 January to 9 December grew 2.53% from 2010 to 2011.
- November is the strongest month; February is the weakest.
- The United Kingdom contributes 85.46% of net sales.
- 72.35% of identified customers are repeat customers.
- The top 20% of products contribute 77.8% of positive net product sales.
""")

st.subheader("Recommended Management Actions")
table_text = """
| Area | Action |
|---|---|
| Sales planning | Set weekly targets from the forecast |
| Demand forecasting | Update the model regularly and monitor the challenger model |
| Revenue monitoring | Track net sales and cancellations separately |
| Product management | Secure stock of top products; review low performers |
| Customer retention | Reward and manage high-value repeat customers |
| Market expansion | Test campaigns in EIRE, Netherlands, Germany and France |
| Operational efficiency | Confirm unusually large orders; capture customer IDs |
"""
st.markdown(table_text)