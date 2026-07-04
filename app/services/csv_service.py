import pandas as pd


def clean_csv(file_path: str):
    """
    Read the CSV file and do basic cleaning:
    - remove duplicate rows
    - uppercase the status column
    - remove $ from amount and convert to float
    - parse date column
    - fill missing category with 'Unknown'
    Returns a list of dicts (one per cleaned transaction row)
    """

    df = pd.read_csv(file_path)

    # lowercase all column names so we don't have to worry about case
    df.columns = [col.strip().lower() for col in df.columns]

    # --- remove duplicate rows ---
    df = df.drop_duplicates()

    # --- clean status column: make it uppercase ---
    if "status" in df.columns:
        df["status"] = df["status"].astype(str).str.strip().str.upper()

    # --- clean amount column: remove $ and commas, convert to float ---
    if "amount" in df.columns:
        df["amount"] = df["amount"].astype(str).str.replace("$", "", regex=False)
        df["amount"] = df["amount"].str.replace(",", "", regex=False).str.strip()
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")  # invalid becomes NaN

    # --- parse date column ---
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["date"] = df["date"].dt.strftime("%Y-%m-%d")  # convert back to clean string
        df["date"] = df["date"].where(df["date"].notna(), None)

    # --- fill missing category ---
    if "category" in df.columns:
        df["category"] = df["category"].fillna("Unknown")
        df["category"] = df["category"].replace("", "Unknown")
    else:
        df["category"] = "Unknown"

    # drop rows where amount is still NaN after cleaning
    df = df.dropna(subset=["amount"])

    # convert the dataframe to a list of dicts so we can save to DB easily
    rows = df.to_dict(orient="records")

    return rows
