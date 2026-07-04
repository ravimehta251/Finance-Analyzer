from collections import defaultdict
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models import Job, Transaction
from app.schemas import (
    JobCreateResponse,
    JobStatusResponse,
    JobResultsResponse,
    JobListItem,
    SummaryOut,
    TransactionOut,
    CleanedTransaction,
    FlaggedAnomaly,
    CategoryBreakdownItem,
)
from app.utils.helpers import save_upload_file
from app.worker.tasks import process_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


# --- POST /jobs/upload ---
@router.post("/upload", response_model=JobCreateResponse)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # only accept CSV files
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")

    # save the file to uploads folder
    file_path = save_upload_file(file)

    # create a new job record in DB
    job = Job(filename=file.filename, status="pending")
    db.add(job)
    db.commit()
    db.refresh(job)

    # kick off the background celery task immediately
    process_job.delay(job.id, file_path)

    return JobCreateResponse(job_id=job.id, message="File uploaded. Processing started.")


# --- GET /jobs/{id}/status ---
@router.get("/{job_id}/status", response_model=JobStatusResponse)
def get_job_status(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    summary_out = None
    # include summary only if job is completed
    if job.status == "completed" and job.summary:
        summary_out = SummaryOut.model_validate(job.summary)

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        filename=job.filename,
        created_at=job.created_at,
        summary=summary_out,
    )


# --- GET /jobs/{id}/results ---
@router.get("/{job_id}/results", response_model=JobResultsResponse)
def get_job_results(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # if job is not done yet, return a friendly message instead of an error
    if job.status not in ("completed", "failed"):
        return JobResultsResponse(
            job_id=job.id,
            status=job.status,
            message="Results are not available yet.",
            cleaned_transactions=[],
            flagged_anomalies=[],
            category_breakdown=[],
            summary=None,
        )

    # get all transactions saved for this job
    all_transactions = db.query(Transaction).filter(Transaction.job_id == job_id).all()

    # --- build cleaned_transactions list ---
    cleaned = []
    for t in all_transactions:
        cleaned.append(CleanedTransaction(
            txn_id=t.transaction_id,
            date=t.date,
            merchant=t.merchant,
            amount=t.amount,
            currency=t.currency,
            status=t.status,
            category=t.category,
            account_id=t.account_id,
            notes=t.notes,
        ))

    # --- build flagged_anomalies list (only anomaly rows) ---
    flagged = []
    for t in all_transactions:
        if t.is_anomaly:
            flagged.append(FlaggedAnomaly(
                txn_id=t.transaction_id,
                merchant=t.merchant,
                amount=t.amount,
                currency=t.currency,
                account_id=t.account_id,
                reason=t.anomaly_reason,
            ))

    # --- build category_breakdown list ---
    # group by category: count rows and sum spend
    category_totals = defaultdict(lambda: {"count": 0, "spend": 0.0})
    for t in all_transactions:
        cat = t.category or "Other"
        category_totals[cat]["count"] += 1
        category_totals[cat]["spend"] += t.amount or 0.0

    category_breakdown = []
    for cat, data in sorted(category_totals.items()):
        category_breakdown.append(CategoryBreakdownItem(
            category=cat,
            transaction_count=data["count"],
            total_spend=round(data["spend"], 2),
        ))

    # --- summary ---
    summary_out = None
    if job.summary:
        summary_out = SummaryOut.model_validate(job.summary)

    return JobResultsResponse(
        job_id=job.id,
        status=job.status,
        cleaned_transactions=cleaned,
        flagged_anomalies=flagged,
        category_breakdown=category_breakdown,
        summary=summary_out,
    )


# --- GET /jobs ---
@router.get("", response_model=list[JobListItem])
def list_jobs(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Job)

    # filter by status if provided
    if status:
        query = query.filter(Job.status == status)

    jobs = query.order_by(Job.created_at.desc()).all()

    return [
        JobListItem(
            job_id=j.id,
            status=j.status,
            filename=j.filename,
            row_count=j.row_count,     # how many rows were processed
            created_at=j.created_at,
        )
        for j in jobs
    ]
