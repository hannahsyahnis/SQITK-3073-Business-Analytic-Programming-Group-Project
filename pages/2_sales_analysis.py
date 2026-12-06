import plotly.express as px
import streamlit as st
from src.dashboard_utils import DAYS, MONTHS, get_data, monthly_net, plot, split, table

st.title("Sales Analysis")
data = get_data()
sales, _ = split(data)

plot(px.line(monthly_net(data), x="period", y="net_sales", markers=True,
             title="Monthly Net Sales", labels={"period": "Month", "net_sales": "GBP"}))

st.subheader("Yearly Sales Comparison")
by_month = data.groupby(["year", "month"])["total_sales"].sum().reset_index()
by_month["year"] = by_month["year"].astype(str)
by_month["month_name"] = by_month["month"].map(lambda m: MONTHS[m - 1])
plot(px.bar(by_month, x="month_name", y="total_sales", color="year", barmode="group",
            category_orders={"month_name": MONTHS},
            labels={"month_name": "Month", "total_sales": "Net Sales (GBP)"}))
yearly = data.groupby("year")["total_sales"].sum().round(2).rename("net_sales").reset_index()
table(yearly)
st.caption("2009 contains December only; 2011 ends on 9 December.")