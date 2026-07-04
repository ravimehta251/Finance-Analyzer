import os
import time
import json
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# configure gemini with API key
genai.configure(api_key=os.getenv("GEMINI_API_KEY", ""))

# valid categories we want gemini to pick from
VALID_CATEGORIES = [
    "Food", "Shopping", "Travel", "Transport",
    "Utilities", "Cash Withdrawal", "Entertainment", "Other"
]


def classify_categories(transactions: list):
    """
    For transactions where category is 'Unknown', ask Gemini to classify them.
    We batch them together in one request to save API calls.
    Retries up to 3 times if it fails.
    Returns the transactions list with categories filled in where possible.
    """

    # find rows that need classification
    unknown_indices = []
    unknown_rows = []

    for i, txn in enumerate(transactions):
        if txn.get("category", "Unknown") in ("Unknown", "", None):
            unknown_indices.append(i)
            unknown_rows.append(txn)

    # if nothing to classify, return as is
    if not unknown_rows:
        return transactions

    # build a simple prompt for gemini
    rows_text = ""
    for j, row in enumerate(unknown_rows):
        merchant = row.get("merchant", "unknown")
        amount = row.get("amount", 0)
        rows_text += f"{j+1}. Merchant: {merchant}, Amount: {amount}\n"

    prompt = f"""You are a financial transaction classifier.
Classify each transaction into exactly one of these categories:
{', '.join(VALID_CATEGORIES)}

Transactions:
{rows_text}

Reply ONLY with a JSON array of strings, one category per transaction, in order.
Example: ["Food", "Shopping", "Travel"]
Do not add any explanation."""

    model = genai.GenerativeModel("gemini-3.5-flash")

    # try up to 3 times
    for attempt in range(3):
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()

            # sometimes gemini wraps it in ```json ... ```
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
                text = text.strip()

            categories = json.loads(text)

            # fill in the classifications
            for j, idx in enumerate(unknown_indices):
                if j < len(categories) and categories[j] in VALID_CATEGORIES:
                    transactions[idx]["category"] = categories[j]
                else:
                    # gemini gave something unexpected, mark as Other
                    transactions[idx]["category"] = "Other"

            return transactions

        except Exception as e:
            print(f"Gemini classify attempt {attempt + 1} failed: {e}")
            time.sleep(2)  # wait a bit before retrying

    # all 3 attempts failed - mark llm_failed for those rows
    for idx in unknown_indices:
        transactions[idx]["llm_failed"] = True
        transactions[idx]["category"] = "Other"  # fallback

    return transactions


def generate_summary(transactions: list):
    """
    Ask Gemini to generate a narrative summary and risk level for the transactions.
    Returns a dict with narrative and risk_level.
    """

    if not transactions:
        return {"narrative": "No transactions to summarize.", "risk_level": "Low"}

    # build a short summary of the data to send to gemini
    total = len(transactions)
    anomaly_count = sum(1 for t in transactions if t.get("is_anomaly", False))

    # get top 5 merchants by amount
    from collections import Counter
    merchants = [t.get("merchant", "Unknown") for t in transactions if t.get("merchant")]
    top_merchants = Counter(merchants).most_common(5)
    top_merchants_text = ", ".join([f"{m[0]} ({m[1]} txns)" for m in top_merchants])

    total_inr = sum(t.get("amount", 0) for t in transactions if t.get("currency", "").upper() == "INR")
    total_usd = sum(t.get("amount", 0) for t in transactions if t.get("currency", "").upper() == "USD")

    prompt = f"""You are a financial analyst. Analyze this transaction data and write a short summary.

Total transactions: {total}
Total spend (INR): {round(total_inr, 2)}
Total spend (USD): {round(total_usd, 2)}
Anomalous transactions: {anomaly_count}
Top merchants: {top_merchants_text}

Write:
1. A 2-3 sentence narrative about the spending pattern.
2. A risk level: Low, Medium, or High (based on anomaly count and suspicious patterns).

Reply in this exact JSON format:
{{"narrative": "your narrative here", "risk_level": "Low"}}"""

    model = genai.GenerativeModel("gemini-3.5-flash")

    for attempt in range(3):
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()

            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
                text = text.strip()

            result = json.loads(text)
            return result

        except Exception as e:
            print(f"Gemini summary attempt {attempt + 1} failed: {e}")
            time.sleep(2)

    # if all attempts fail, return a basic summary
    return {
        "narrative": f"Processed {total} transactions with {anomaly_count} anomalies detected.",
        "risk_level": "Medium" if anomaly_count > 0 else "Low"
    }
