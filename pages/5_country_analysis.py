import pandas as pd
import plotly.express as px
import streamlit as st
from src.dashboard_utils import get_data, plot, query, split, table

st.title("Country Analysis")
data = get_data()
sales, _ = split(data)

country = data.groupby("country")["total_sales"].sum().rename("net_sales").reset_index()
country["orders"] = country["country"].map(sales.groupby("country")["invoice"].nunique()).fillna(0).astype(int)
total = country["net_sales"].sum()
country["share_%"] = country["net_sales"] / total * 100 if total else 0
country = country.sort_values("net_sales", ascending=False).round(2)

plot(px.bar(country.head(10), x="country", y="net_sales", title="Sales by Country (Top 10)",
            labels={"country": "", "net_sales": "Net Sales (GBP)"}))

international = country[country["country"] != "United Kingdom"]
left, right = st.columns(2)
with left:
    plot(px.bar(international.head(10), x="net_sales", y="country", orientation="h",
                title="Top International Markets (excluding UK)",
                labels={"net_sales": "GBP", "country": ""}).update_yaxes(autorange="reversed"))
with right:
    group = data["country"].eq("United Kingdom").map({True: "United Kingdom", False: "International"})
    mix = data.groupby(group)["total_sales"].sum().clip(lower=0).reset_index()
    plot(px.pie(mix, names="country", values="total_sales", title="Revenue Contribution", hole=0.4))
table(country)
st.info("Decision support: retain the UK base and test growth campaigns in the largest overseas markets.")


# ---------- Phase 8: currency view using the Frankfurter API ----------
st.subheader("International Sales in Other Currencies (API)")
if query("SELECT name FROM sqlite_master WHERE name = 'fx_rates'").empty:
    st.warning("Exchange rates not found. Run: python src/phase8_api.py")
    st.stop()

EURO_MARKETS = ["Austria", "Belgium", "Cyprus", "Finland", "France", "Germany", "Greece",
                "EIRE", "Italy", "Malta", "Netherlands", "Portugal", "Spain"]
currency = st.selectbox("Reporting currency", ["EUR", "USD", "MYR"])
foreign = data[data["country"] != "United Kingdom"]
if currency == "EUR":
    foreign = foreign[foreign["country"].isin(EURO_MARKETS)]
    st.caption("EUR view shows selected euro-area markets only.")
if foreign.empty:
    st.info("No matching international sales for the selected filters.")
    st.stop()

rates = query("SELECT * FROM fx_rates")
rates["rate_date"] = pd.to_datetime(rates["rate_date"]).astype("datetime64[ns]")
rows = foreign[["country", "invoice_date", "total_sales"]].copy()
rows["day"] = rows["invoice_date"].dt.normalize().astype("datetime64[ns]")
# Each sale uses the rate of its date, or the latest earlier rate (weekends, holidays)
rows = pd.merge_asof(rows.sort_values("day"), rates.sort_values("rate_date"),
                     left_on="day", right_on="rate_date", direction="backward")
rows["converted"] = rows["total_sales"] * rows[currency]

result = rows.groupby("country").agg(net_sales_gbp=("total_sales", "sum"),
                                     converted=("converted", "sum")).reset_index()
result["average_rate"] = result["converted"] / result["net_sales_gbp"].where(result["net_sales_gbp"] != 0)
result = result.sort_values("converted", ascending=False)
result = result.rename(columns={"converted": f"net_sales_{currency.lower()}"})

plot(px.bar(result.head(10), x="country", y=f"net_sales_{currency.lower()}",
            title=f"Top International Markets in {currency}", labels={"country": ""}))
table(result.round(4))
trend = rates[["rate_date", currency]]
plot(px.line(trend, x="rate_date", y=currency, title=f"Exchange Rate: 1 GBP to {currency}",
             labels={"rate_date": "Date"}))
st.caption("Source: Frankfurter API. Invoices are in GBP, so converted values are "
           "reference estimates, not amounts actually received.")