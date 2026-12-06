"""Phase 5: Exploratory Data Analysis using the SQLite3 database."""
from pathlib import Path
import sqlite3
import matplotlib
matplotlib.use("Agg")  # save charts to files without opening windows
import matplotlib.pyplot as plt
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "database" / "retail.db"
OUT_DIR = BASE_DIR / "docs" / "eda"


def load_data():
    """Load product sales and cancellations/returns from SQLite3."""
    query = """
        SELECT invoice, stock_code, product_name, quantity, total_sales,
               invoice_date, year, month, day_of_week, hour,
               transaction_status, customer_id, country
        FROM v_sales
        WHERE item_type = 'Product'
          AND transaction_status IN ('Sale', 'Cancellation/Return')"""
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query(query, conn, parse_dates=["invoice_date"])
    conn.close()
    df["period"] = df["invoice_date"].dt.strftime("%Y-%m")
    return df


def show(title, table, filename):
    print(f"\n{title}\n{table.to_string(index=False)}")
    table.to_csv(OUT_DIR / f"{filename}.csv", index=False)


def chart(table, x, y, title, filename, kind="bar"):
    fig, ax = plt.subplots(figsize=(11, 6))
    data = table.set_index(x)[y]
    if kind == "barh":
        data.iloc[::-1].plot(kind="barh", ax=ax)
        ax.set_ylabel("")
    elif kind == "line":
        data.plot(kind="line", ax=ax, marker="o")
        ax.set_xticks(range(len(data)), data.index, rotation=90)
    else:
        data.plot(kind="bar", ax=ax)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(OUT_DIR / f"{filename}.png", dpi=150)
    plt.close(fig)


def main():
    if not DB_FILE.exists():
        print("retail.db not found. Run Phase 4 first.")
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Loading data from SQLite3...")
    df = load_data()
    sales = df[df["transaction_status"] == "Sale"]
    returns = df[df["transaction_status"] == "Cancellation/Return"]

    # 1. Key performance indicators
    gross = sales["total_sales"].sum()
    cancelled = returns["total_sales"].sum()
    orders = sales["invoice"].nunique()
    kpi = pd.DataFrame([
        ("Gross sales (GBP)", gross),
        ("Cancellations/returns (GBP)", cancelled),
        ("Net sales (GBP)", gross + cancelled),
        ("Total orders", orders),
        ("Identified customers", sales["customer_id"].nunique()),
        ("Average order value, gross (GBP)", gross / orders),
    ], columns=["KPI", "Value"]).round(2)
    show("1. KEY PERFORMANCE INDICATORS", kpi, "01_kpi")

    # 2. Monthly trend
    monthly = df.groupby("period").agg(net_sales=("total_sales", "sum")).reset_index()
    extra = sales.groupby("period").agg(gross_sales=("total_sales", "sum"),
                                        orders=("invoice", "nunique")).reset_index()
    monthly = extra.merge(monthly, on="period").round(2)
    show("2. MONTHLY SALES (2011-12 is incomplete)", monthly, "02_monthly")
    chart(monthly, "period", "net_sales", "Monthly Net Product Sales (GBP)", "02_monthly", "line")

    # 3. Yearly comparison using the same dates (1 Jan to 9 Dec)
    same = df[df["year"].isin([2010, 2011])
              & ((df["month"] < 12) | (df["invoice_date"].dt.day <= 9))]
    yearly = same.groupby("year").agg(net_sales=("total_sales", "sum")).reset_index().round(2)
    yearly["growth_%"] = (yearly["net_sales"].pct_change() * 100).round(2)
    show("3. YEARLY COMPARISON (1 Jan - 9 Dec)", yearly, "03_yearly")
    chart(yearly, "year", "net_sales", "Net Sales, 1 January to 9 December (GBP)", "03_yearly")

    # 4. Products
    products = df.groupby("stock_code").agg(
        product_name=("product_name", "first"),
        net_units=("quantity", "sum"),
        net_sales=("total_sales", "sum")).reset_index()
    order_count = sales.groupby("stock_code")["invoice"].nunique().rename("orders")
    products = products.join(order_count, on="stock_code").fillna({"orders": 0}).round(2)
    top_value = products.nlargest(10, "net_sales")
    top_units = products.nlargest(10, "net_units")
    # Low performers: sold at least once in 2011, ordered 10+ times, lowest net sales
    active = sales.loc[sales["year"] == 2011, "stock_code"].unique()
    pool = products[products["stock_code"].isin(active) & (products["orders"] >= 10)]
    low = pool.nsmallest(10, "net_sales")
    show("4A. TOP 10 PRODUCTS BY NET SALES", top_value, "04a_top_sales")
    show("4B. TOP 10 PRODUCTS BY NET UNITS", top_units, "04b_top_units")
    show("4C. LOW-PERFORMING PRODUCTS (active in 2011, 10+ orders)", low, "04c_low")
    chart(top_value, "product_name", "net_sales", "Top 10 Products by Net Sales (GBP)", "04a_top_sales", "barh")
    ranked = products.loc[products["net_sales"] > 0, "net_sales"].sort_values(ascending=False)
    top20 = ranked.head(int(len(ranked) * 0.2)).sum() / ranked.sum() * 100
    print(f"\nTop 20% of products contribute {top20:.1f}% of positive net product sales")

    # 5. Countries
    country = df.groupby("country").agg(net_sales=("total_sales", "sum")).reset_index()
    country["share_%"] = country["net_sales"] / country["net_sales"].sum() * 100
    country = country.sort_values("net_sales", ascending=False).round(2)
    show("5. TOP 10 COUNTRIES", country.head(10), "05_country")
    chart(country[country["country"] != "United Kingdom"].head(10), "country", "net_sales",
          "Top 10 Markets Outside the UK, Net Sales (GBP)", "05_country", "barh")

    # 6. Customers
    known = df.dropna(subset=["customer_id"])
    cust = known.groupby("customer_id").agg(net_sales=("total_sales", "sum"))
    cust["orders"] = known[known["transaction_status"] == "Sale"].groupby("customer_id")["invoice"].nunique()
    cust = cust.dropna(subset=["orders"]).reset_index()
    cust = cust.astype({"customer_id": int, "orders": int}).round(2)
    repeat = cust[cust["orders"] > 1]
    top10pct = cust.nlargest(int(len(cust) * 0.1), "net_sales")["net_sales"].sum()
    behaviour = pd.DataFrame([
        ("Customers with sales", len(cust)),
        ("Repeat customers (2+ orders)", len(repeat)),
        ("Repeat customer rate (%)", len(repeat) / len(cust) * 100),
        ("Repeat customers' share of identified net sales (%)", repeat["net_sales"].sum() / cust["net_sales"].sum() * 100),
        ("Top 10% customers' share of identified net sales (%)", top10pct / cust["net_sales"].sum() * 100),
        ("Median orders per customer", cust["orders"].median()),
        ("Median net spend per customer (GBP)", cust["net_sales"].median()),
        ("Gross sales without customer ID (%)", sales.loc[sales["customer_id"].isna(), "total_sales"].sum() / gross * 100),
    ], columns=["Measure", "Value"]).round(2)
    show("6A. CUSTOMER BEHAVIOUR", behaviour, "06a_customer")
    show("6B. TOP 10 CUSTOMERS", cust.nlargest(10, "net_sales"), "06b_top_customers")

    # 7. Cancellations and returns
    rate = abs(cancelled) / gross * 100
    print(f"\n7. Cancellation/return value is {rate:.2f}% of gross sales")
    top_ret = returns.groupby(["stock_code", "product_name"]).agg(
        value=("total_sales", "sum"), units=("quantity", "sum")).reset_index()
    show("7A. TOP 10 PRODUCTS BY CANCELLED/RETURNED VALUE", top_ret.nsmallest(10, "value").round(2), "07a_returns")
    ret_month = returns.groupby("period")["total_sales"].sum().abs()
    ret_rate = (ret_month / sales.groupby("period")["total_sales"].sum() * 100).round(2)
    show("7B. MONTHLY CANCELLATION RATE (%)", ret_rate.rename("rate_%").reset_index(), "07b_return_rate")

    # 8. Peak purchasing periods
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    for column, name, order in [("day_of_week", "08a_day", days), ("hour", "08b_hour", None)]:
        peak = sales.groupby(column).agg(gross_sales=("total_sales", "sum"), orders=("invoice", "nunique"))
        if order:
            peak = peak.reindex(order).fillna(0)
        peak = peak.reset_index().round(2)
        show(f"8. SALES BY {column.upper()}", peak, name)
        chart(peak, column, "orders", f"Orders by {column.replace('_', ' ').title()}", name)

    # 9. Seasonality: Dec 2009 - Nov 2011 gives exactly two of every month
    full = df[df["period"] <= "2011-11"]
    season = (full.groupby("month")["total_sales"].sum() / 2).round(2).rename("avg_net_sales").reset_index()
    season["index"] = (season["avg_net_sales"] / season["avg_net_sales"].mean() * 100).round(1)
    show("9. SEASONAL PATTERN (average of two years)", season, "09_season")
    chart(season, "month", "avg_net_sales", "Average Net Sales by Calendar Month (GBP)", "09_season")

    print("\nPhase 5 completed successfully.")


if __name__ == "__main__":
    main()