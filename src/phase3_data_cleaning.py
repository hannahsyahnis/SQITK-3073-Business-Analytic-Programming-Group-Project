"""Phase 3: Data Cleaning and Processing (Online Retail II)."""
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "processed" / "combined_raw.csv"
OUTPUT_FILE = BASE_DIR / "data" / "processed" / "cleaned_data.csv"
DOCS_DIR = BASE_DIR / "docs"

# Codes that are charges, fees, adjustments, tests or vouchers (not merchandise)
NON_PRODUCT_CODES = [
    "POST", "DOT", "M", "C2", "C3", "D", "S", "B", "BANK CHARGES",
    "ADJUST", "ADJUST2", "AMAZONFEE", "CRUK", "TEST001", "TEST002", "GIFT",
]


def load_data():
    print("Loading combined data...")
    return pd.read_csv(
        INPUT_FILE,
        dtype={"Invoice": str, "StockCode": str, "Description": str},
        parse_dates=["InvoiceDate"],
    )


def remove_overlap(df):
    """Both worksheets contain the same records for 1-9 December 2010."""
    first = df["SourceSheet"] == "Year 2009-2010"
    second_start = df.loc[~first, "InvoiceDate"].min()
    overlap = first & (df["InvoiceDate"] >= second_start)
    return df[~overlap].copy(), int(overlap.sum())


def standardise(df):
    """Rename columns, fix data types and handle missing values."""
    df = df.rename(columns={
        "Invoice": "invoice", "StockCode": "stock_code",
        "Description": "description", "Quantity": "quantity",
        "InvoiceDate": "invoice_date", "Price": "price",
        "Customer ID": "customer_id", "Country": "country",
        "SourceSheet": "source_sheet",
    })
    df["invoice"] = df["invoice"].str.strip().str.upper()
    df["stock_code"] = df["stock_code"].str.strip().str.upper()
    df["country"] = df["country"].str.strip()
    df["description"] = df["description"].str.strip()

    # Missing customer ID is kept as missing; no ID is invented
    df["customer_id"] = df["customer_id"].astype("Int64")

    # One consistent product name per stock code (the most frequent one,
    # taken from rows with a positive price to avoid warehouse notes)
    named = df[(df["price"] > 0) & df["description"].notna()]
    counts = named.groupby(["stock_code", "description"]).size().reset_index(name="n")
    counts = counts.sort_values(["stock_code", "n", "description"],
                                ascending=[True, False, True])
    names = counts.drop_duplicates("stock_code").set_index("stock_code")["description"]
    df["product_name"] = (df["stock_code"].map(names)
                          .fillna(df["description"]).fillna("Unknown"))
    df["description"] = df["description"].fillna("Unknown")
    return df


def classify(df):
    """Label every row instead of deleting it."""
    # Repeated rows are flagged only: they may be legitimate repeated scans
    key = ["invoice", "stock_code", "description", "quantity",
           "invoice_date", "price", "customer_id", "country"]
    df["is_repeated_row"] = df.duplicated(subset=key, keep="first").astype(int)

    non_product = (df["stock_code"].isin(NON_PRODUCT_CODES)
                   | df["stock_code"].str.startswith("GIFT_"))
    df["item_type"] = np.where(non_product, "Non-Product", "Product")

    # The first matching rule wins
    conditions = [
        df["invoice"].str.startswith("A") | (df["price"] < 0),
        df["invoice"].str.startswith("C"),
        df["quantity"] <= 0,
        df["price"] == 0,
    ]
    labels = ["Accounting Adjustment", "Cancellation/Return",
              "Stock Adjustment", "Zero Price"]
    df["transaction_status"] = np.select(conditions, labels, default="Sale")
    return df


def add_variables(df):
    df["total_sales"] = (df["quantity"] * df["price"]).round(2)
    df["year"] = df["invoice_date"].dt.year
    df["month"] = df["invoice_date"].dt.month
    df["day"] = df["invoice_date"].dt.day
    df["day_of_week"] = df["invoice_date"].dt.day_name()
    df["hour"] = df["invoice_date"].dt.hour
    return df


def main():
    if not INPUT_FILE.exists():
        print("combined_raw.csv not found. Run Phase 2 first.")
        return
    DOCS_DIR.mkdir(exist_ok=True)

    raw = load_data()
    df, removed = remove_overlap(raw)
    df = add_variables(classify(standardise(df)))

    comparison = pd.DataFrame(
        [
            ("Rows", len(raw), len(df)),
            ("Columns", raw.shape[1], df.shape[1]),
            ("Missing description", raw["Description"].isna().sum(), df["description"].isna().sum()),
            ("Missing customer ID", raw["Customer ID"].isna().sum(), df["customer_id"].isna().sum()),
            ("Exact repeated rows", raw.drop(columns="SourceSheet").duplicated().sum(), df["is_repeated_row"].sum()),
        ],
        columns=["Measure", "Before", "After"],
    )

    status = df.groupby(["transaction_status", "item_type"]).agg(
        rows=("invoice", "size"), value_gbp=("total_sales", "sum")
    ).round(2).reset_index()

    products = df[df["item_type"] == "Product"]
    gross = products.loc[products["transaction_status"] == "Sale", "total_sales"].sum()
    returns = products.loc[products["transaction_status"] == "Cancellation/Return", "total_sales"].sum()
    repeated = products.loc[(products["transaction_status"] == "Sale")
                            & (products["is_repeated_row"] == 1), "total_sales"].sum()

    print(f"\nOverlapping rows removed: {removed:,}")
    print("\nBEFORE AND AFTER CLEANING")
    print(comparison.to_string(index=False))
    print("\nTRANSACTION STATUS SUMMARY")
    print(status.to_string(index=False))
    print("\nPRODUCT SALES (GBP)")
    print(f"Gross sales            : {gross:,.2f}")
    print(f"Cancellations/returns  : {returns:,.2f}")
    print(f"Net sales              : {gross + returns:,.2f}")
    print(f"Value of repeated rows : {repeated:,.2f} ({repeated / gross:.2%} of gross)")

    comparison.to_csv(DOCS_DIR / "cleaning_before_after.csv", index=False)
    status.to_csv(DOCS_DIR / "transaction_status_summary.csv", index=False)
    print("\nSaving cleaned data...")
    df.to_csv(OUTPUT_FILE, index=False)
    print("Phase 3 completed successfully.")


if __name__ == "__main__":
    main()
    