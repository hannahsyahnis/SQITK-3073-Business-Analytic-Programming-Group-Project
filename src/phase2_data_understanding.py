"""Phase 2: Data Retrieval and Understanding (Online Retail II)."""
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_FILE = BASE_DIR / "data" / "raw" / "online_retail_II.xlsx"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DOCS_DIR = BASE_DIR / "docs"


def load_data():
    """Read every worksheet and combine them. No rows are removed."""
    print("Reading Excel file. This may take several minutes...")
    sheets = pd.read_excel(
        RAW_FILE,
        sheet_name=None,
        dtype={"Invoice": str, "StockCode": str, "Description": str},
    )
    frames = []
    for name, frame in sheets.items():
        print(f"  {name}: {len(frame):,} rows, "
              f"{frame['InvoiceDate'].min()} to {frame['InvoiceDate'].max()}")
        frame["SourceSheet"] = name
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def create_data_dictionary(df):
    """Describe each variable and its business relevance."""
    details = {
        "Invoice": ("Invoice number; prefix C means cancellation", "Counts orders and tracks cancellations"),
        "StockCode": ("Product or item code", "Identifies products and non-product charges"),
        "Description": ("Product name or note", "Supports product analysis"),
        "Quantity": ("Units per transaction line", "Measures demand and returns"),
        "InvoiceDate": ("Date and time of transaction", "Supports trends and forecasting"),
        "Price": ("Unit price in pounds sterling", "Used to calculate revenue"),
        "Customer ID": ("Customer identifier", "Supports customer behaviour and retention"),
        "Country": ("Customer country", "Supports market analysis"),
        "SourceSheet": ("Worksheet of origin (added by this script)", "Allows data to be traced to its source"),
    }
    rows = []
    for column in df.columns:
        rows.append({
            "Variable": column,
            "Data Type": str(df[column].dtype),
            "Description": details[column][0],
            "Business Relevance": details[column][1],
            "Missing Values": int(df[column].isna().sum()),
            "Unique Values": int(df[column].nunique()),
        })
    return pd.DataFrame(rows)


def check_quality(df):
    """Count data quality issues. This step only reports; it does not clean."""
    original = df.drop(columns="SourceSheet")
    invoice = df["Invoice"].str.upper()
    cancelled = invoice.str.startswith("C")

    sheet1 = df[df["SourceSheet"] == "Year 2009-2010"]
    sheet2 = df[df["SourceSheet"] == "Year 2010-2011"]
    overlap1 = (sheet1["InvoiceDate"] >= sheet2["InvoiceDate"].min()).sum()
    overlap2 = (sheet2["InvoiceDate"] <= sheet1["InvoiceDate"].max()).sum()

    within = df.duplicated().sum()
    # Product codes normally start with five digits
    non_standard = ~df["StockCode"].str.match(r"^\d{5}", na=False)

    checks = [
        ("Total rows", len(df)),
        ("Missing Description", df["Description"].isna().sum()),
        ("Missing Customer ID", df["Customer ID"].isna().sum()),
        ("Exact duplicate rows (all worksheets combined)", original.duplicated().sum()),
        ("Exact duplicate rows (within the same worksheet)", within),
        ("Rows in overlapping period, sheet 1", overlap1),
        ("Rows in overlapping period, sheet 2", overlap2),
        ("Cancellation rows (Invoice starts with C)", cancelled.sum()),
        ("Rows with Invoice starting with A", invoice.str.startswith("A").sum()),
        ("Quantity <= 0", (df["Quantity"] <= 0).sum()),
        ("Negative Quantity but not a C invoice", ((df["Quantity"] < 0) & ~cancelled).sum()),
        ("Price = 0", (df["Price"] == 0).sum()),
        ("Price < 0", (df["Price"] < 0).sum()),
        ("Rows with non-standard StockCode", non_standard.sum()),
    ]
    report = pd.DataFrame(checks, columns=["Check", "Count"])
    report["Percentage of Rows"] = (report["Count"] / len(df) * 100).round(2)
    return report


def main():
    if not RAW_FILE.exists():
        print(f"File not found: {RAW_FILE}")
        return
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    df = load_data()
    print(f"\nCombined dimensions: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"Date range: {df['InvoiceDate'].min()} to {df['InvoiceDate'].max()}")

    dictionary = create_data_dictionary(df)
    report = check_quality(df)

    print("\nDATA DICTIONARY")
    print(dictionary[["Variable", "Data Type", "Missing Values", "Unique Values"]].to_string(index=False))
    print("\nDATA QUALITY REPORT")
    print(report.to_string(index=False))

    dictionary.to_csv(DOCS_DIR / "data_dictionary.csv", index=False)
    report.to_csv(DOCS_DIR / "data_quality_initial.csv", index=False)
    print("\nSaving combined data...")
    df.to_csv(PROCESSED_DIR / "combined_raw.csv", index=False)
    print("Phase 2 completed successfully.")


if __name__ == "__main__":
    main()