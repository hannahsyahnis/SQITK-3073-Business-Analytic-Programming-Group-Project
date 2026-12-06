import plotly.express as px
import streamlit as st
from src.dashboard_utils import get_data, show_kpis, monthly_net, plot

st.title("Executive Overview")
data = get_data()
show_kpis(data)

plot(px.line(monthly_net(data), x="period", y="net_sales", markers=True,
             title="Overall Sales Performance (Monthly Net Sales)",
             labels={"period": "Month", "net_sales": "Net Sales (GBP)"}))

left, right = st.columns(2)
with left:
    top = data.groupby("product_name")["total_sales"].sum().nlargest(5).reset_index()
    plot(px.bar(top, x="total_sales", y="product_name", orientation="h", title="Top 5 Products",
                labels={"total_sales": "Net Sales (GBP)", "product_name": ""})
         .update_yaxes(autorange="reversed"))
with right:
    top = data.groupby("country")["total_sales"].sum().nlargest(5).reset_index()
    plot(px.bar(top, x="country", y="total_sales", title="Top 5 Countries",
                labels={"total_sales": "Net Sales (GBP)", "country": ""}))
st.caption("Product sales only. Postage, fees and adjustments are excluded. "
           "December 2011 is incomplete.")