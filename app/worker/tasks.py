import json
from collections import Counter
from app.worker.celery_worker import celery_app
from app.database import SessionLocal
from app.models import Job, Transaction, JobSummary
from app.services.csv_service import clean_csv
from app.services.anomaly_service import detect_anomalies
from app.services.llm_service import classify_categories, generate_summary


@celery_app.task
def process_job(job_id: int, file_path: str):
    """
    Main background task that does all the heavy lifting:
    1. Clean the CSV
    2. Run anomaly detection
    3. Use Gemini to classify missing categories
    4. Save transactions to DB
    5. Generate and save final summary
    """

    db = SessionLocal()

    try:
        # --- update job status to processing ---
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return

        job.status = "processing"
        db.commit()

        # --- Step 1: clean CSV ---
        print(f"[Job {job_id}] Cleaning CSV...")
        cleaned_rows = clean_csv(file_path)

        # --- Step 2: anomaly detection ---
        print(f"[Job {job_id}] Running anomaly detection...")
        rows_with_anomalies = detect_anomalies(cleaned_rows)

        # --- Step 3: classify missing categories with Gemini ---
        print(f"[Job {job_id}] Classifying categories with Gemini...")
        final_rows = classify_categories(rows_with_anomalies)

        # --- Step 4: save transactions to DB ---
        print(f"[Job {job_id}] Saving transactions to DB...")

        # save how many rows we processed
        job.row_count = len(final_rows)
        db.commit()

        for row in final_rows:
            txn = Transaction(
                job_id=job_id,
                transaction_id=str(row.get("transaction_id", "") or row.get("txn_id", "")),
                account_id=str(row.get("account_id", "")),
                date=str(row.get("date", "")) if row.get("date") else None,
                merchant=str(row.get("merchant", "")),
                amount=float(row.get("amount", 0)),
                currency=str(row.get("currency", "")),
                category=str(row.get("category", "Other")),
                status=str(row.get("status", "")),
                notes=str(row.get("notes", "")) if row.get("notes") else None,
                is_anomaly=bool(row.get("is_anomaly", False)),
                anomaly_reason=row.get("anomaly_reason"),
                llm_failed=bool(row.get("llm_failed", False)),
            )
            db.add(txn)

        db.commit()

        # --- Step 5: generate summary ---
        print(f"[Job {job_id}] Generating summary...")

        total_inr = sum(
            float(r.get("amount", 0)) for r in final_rows
            if str(r.get("currency", "")).upper() == "INR"
        )
        total_usd = sum(
            float(r.get("amount", 0)) for r in final_rows
            if str(r.get("currency", "")).upper() == "USD"
        )
        anomaly_count = sum(1 for r in final_rows if r.get("is_anomaly", False))

        # top 5 merchants
        merchants = [r.get("merchant", "") for r in final_rows if r.get("merchant")]
        top_merchants_counter = Counter(merchants).most_common(5)
        top_merchants_str = json.dumps([m[0] for m in top_merchants_counter])

        # ask gemini for narrative + risk level
        summary_data = generate_summary(final_rows)

        job_summary = JobSummary(
            job_id=job_id,
            total_spend_inr=round(total_inr, 2),
            total_spend_usd=round(total_usd, 2),
            top_merchants=top_merchants_str,
            anomaly_count=anomaly_count,
            narrative=summary_data.get("narrative"),
            risk_level=summary_data.get("risk_level", "Low"),
        )
        db.add(job_summary)

        # mark job as completed
        job.status = "completed"
        db.commit()
        print(f"[Job {job_id}] Done!")

    except Exception as e:
        # something went wrong - mark job as failed
        print(f"[Job {job_id}] Failed: {e}")
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_message = str(e)
                db.commit()
        except Exception:
            pass

    finally:
        db.close()
