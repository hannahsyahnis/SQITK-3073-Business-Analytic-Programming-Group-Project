import plotly.express as px
import streamlit as st
from src.dashboard_utils import get_data, plot, split, table

st.title("Customer Analysis")
data = get_data()
sales, _ = split(data)
known = data.dropna(subset=["customer_id"])
known_sales = sales.dropna(subset=["customer_id"])
if known_sales.empty:
    st.warning("No identified customers for the selected filters.")
    st.stop()

customers = known.groupby("customer_id").agg(net_sales=("total_sales", "sum"))
customers["orders"] = known_sales.groupby("customer_id")["invoice"].nunique()
customers = customers.dropna(subset=["orders"]).reset_index()
customers = customers.astype({"customer_id": int, "orders": int}).round(2)
repeat = customers[customers["orders"] > 1]
total = customers["net_sales"].sum()

cols = st.columns(4)
cols[0].metric("Identified Customers", f"{len(customers):,}")
cols[1].metric("Repeat Customers", f"{len(repeat):,}")
cols[2].metric("Repeat Rate", f"{len(repeat) / len(customers):.1%}")
cols[3].metric("Repeat Share of Net Sales", f"{repeat['net_sales'].sum() / total:.1%}" if total else "n/a")

top = customers.nlargest(10, "net_sales").astype({"customer_id": str})
plot(px.bar(top, x="customer_id", y="net_sales", title="Top 10 Customers by Net Sales",
            labels={"customer_id": "Customer ID", "net_sales": "GBP"}).update_xaxes(type="category"))
table(top)

st.subheader("Purchasing Behaviour and Spending Patterns")
left, right = st.columns(2)
with left:
    bands = customers["orders"].clip(upper=10).value_counts().sort_index().reset_index()
    bands["orders"] = bands["orders"].astype(str).replace("10", "10+")
    plot(px.bar(bands, x="orders", y="count", title="Customers by Number of Orders",
                labels={"orders": "Orders", "count": "Customers"}).update_xaxes(type="category"))
with right:
    limit = customers["net_sales"].quantile(0.95)
    plot(px.histogram(customers[customers["net_sales"] <= limit], x="net_sales", nbins=40,
                      title="Customer Spending (lowest 95%)", labels={"net_sales": "Net Spend (GBP)"}))
missing = sales.loc[sales["customer_id"].isna(), "total_sales"].sum()
st.caption(f"£{missing:,.0f} of gross sales in this selection has no customer ID "
           "and is not included on this page.")
st.info("Decision support: offer retention and account management programmes to high-value customers.")
