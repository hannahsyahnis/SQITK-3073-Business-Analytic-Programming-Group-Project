import plotly.express as px
import streamlit as st
from src.dashboard_utils import get_data, plot, split, table

st.title("Product Analysis")
data = get_data()
sales, _ = split(data)

products = data.groupby("stock_code").agg(
    product_name=("product_name", "first"),
    net_units=("quantity", "sum"),
    net_sales=("total_sales", "sum")).reset_index()
orders = sales.groupby("stock_code")["invoice"].nunique().rename("orders")
products = products.join(orders, on="stock_code").fillna({"orders": 0})
products["orders"] = products["orders"].astype(int)
positive_total = products.loc[products["net_sales"] > 0, "net_sales"].sum()
products["contribution_%"] = (products["net_sales"].clip(lower=0) / positive_total * 100
                              if positive_total else 0)
products = products.round(2)

left, right = st.columns(2)
with left:
    top = products.nlargest(10, "net_sales")
    plot(px.bar(top, x="net_sales", y="product_name", orientation="h",
                title="Top 10 Products by Net Sales",
                labels={"net_sales": "GBP", "product_name": ""}).update_yaxes(autorange="reversed"))
with right:
    top = products.nlargest(10, "net_units")
    plot(px.bar(top, x="net_units", y="product_name", orientation="h",
                title="Top 10 Products by Net Quantity",
                labels={"net_units": "Units", "product_name": ""}).update_yaxes(autorange="reversed"))

st.subheader("Product Revenue Contribution")
share = products.nlargest(10, "net_sales")["contribution_%"].sum()
st.metric("Top 10 products' share of positive product sales", f"{share:.1f}%")
table(products.sort_values("net_sales", ascending=False))

st.subheader("Low-Performing Products")
minimum = st.slider("Minimum number of orders", 1, 50, 10)
latest = sales.loc[sales["year"] == sales["year"].max(), "stock_code"].unique()
pool = products[products["stock_code"].isin(latest) & (products["orders"] >= minimum)]
table(pool.nsmallest(10, "net_sales"))
st.caption("Products sold in the latest selected year with at least the chosen number of orders, "
           "ranked by lowest net sales.")
st.info("Decision support: protect availability of top products; review low performers for "
        "bundling, promotion or discontinuation.")