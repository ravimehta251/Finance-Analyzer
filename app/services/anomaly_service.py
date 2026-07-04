import pandas as pd


# These merchants are considered suspicious when combined with USD currency
SUSPICIOUS_MERCHANTS = ["swiggy", "ola", "irctc"]


def detect_anomalies(transactions: list):
    """
    Mark a transaction as anomaly if:
    1. amount > 3 * median amount for that account_id
    2. currency is USD AND merchant is one of Swiggy/Ola/IRCTC
       (these are Indian merchants, so USD doesn't make sense)

    Takes a list of dicts, returns the same list with is_anomaly and anomaly_reason filled in.
    """

    if not transactions:
        return transactions

    df = pd.DataFrame(transactions)

    # make sure we have the columns we need
    if "amount" not in df.columns:
        return transactions

    # calculate median amount per account
    if "account_id" in df.columns:
        account_medians = df.groupby("account_id")["amount"].median()
    else:
        # if no account_id column, use overall median
        overall_median = df["amount"].median()
        account_medians = None

    results = []

    for i, row in df.iterrows():
        is_anomaly = False
        reason = None

        amount = row.get("amount", 0) or 0
        currency = str(row.get("currency", "")).strip().upper()
        merchant = str(row.get("merchant", "")).strip().lower()
        account = row.get("account_id", "unknown")

        # --- Rule 1: amount > 3x account median ---
        if account_medians is not None and account in account_medians.index:
            median_val = account_medians[account]
        else:
            median_val = df["amount"].median() if overall_median is None else overall_median

        if median_val and amount > 3 * median_val:
            is_anomaly = True
            reason = f"Amount {amount} is more than 3x the account median {round(median_val, 2)}"

        # --- Rule 2: USD + Indian merchant ---
        merchant_match = any(sus in merchant for sus in SUSPICIOUS_MERCHANTS)
        if currency == "USD" and merchant_match:
            is_anomaly = True
            # append to reason if already set
            usd_reason = f"USD transaction at Indian merchant '{row.get('merchant')}'"
            reason = f"{reason} | {usd_reason}" if reason else usd_reason

        row_dict = row.to_dict()
        row_dict["is_anomaly"] = is_anomaly
        row_dict["anomaly_reason"] = reason

        results.append(row_dict)

    return results
