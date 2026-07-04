from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict
from datetime import datetime
import json


# --- Job Schemas ---

class JobCreateResponse(BaseModel):
    job_id: int
    message: str


class SummaryOut(BaseModel):
    total_spend_inr: float
    total_spend_usd: float
    top_merchants: Optional[List[str]] = None   # clean list, not a JSON string
    anomaly_count: int
    narrative: Optional[str] = None
    risk_level: Optional[str] = None

    # top_merchants is stored as JSON string in DB, parse it here
    @field_validator("top_merchants", mode="before")
    @classmethod
    def parse_top_merchants(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return []
        return v

    class Config:
        from_attributes = True


class JobStatusResponse(BaseModel):
    job_id: int
    status: str
    filename: str
    created_at: datetime
    summary: Optional[SummaryOut] = None  # only included when status is completed

    class Config:
        from_attributes = True


class JobListItem(BaseModel):
    job_id: int
    status: str
    filename: str
    row_count: Optional[int] = None       # how many rows were in the CSV
    created_at: datetime

    class Config:
        from_attributes = True


# --- Transaction Schemas ---

class TransactionOut(BaseModel):
    id: int
    transaction_id: Optional[str] = None
    account_id: Optional[str] = None
    date: Optional[str] = None
    merchant: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    is_anomaly: bool
    anomaly_reason: Optional[str] = None
    llm_failed: bool

    class Config:
        from_attributes = True


# --- New schemas used ONLY by GET /jobs/{job_id}/results ---

class CleanedTransaction(BaseModel):
    txn_id: Optional[str] = None
    date: Optional[str] = None
    merchant: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    account_id: Optional[str] = None
    notes: Optional[str] = None


class FlaggedAnomaly(BaseModel):
    txn_id: Optional[str] = None
    merchant: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    account_id: Optional[str] = None
    reason: Optional[str] = None


class CategoryBreakdownItem(BaseModel):
    category: str
    transaction_count: int
    total_spend: float


class JobResultsResponse(BaseModel):
    job_id: int
    status: str
    message: Optional[str] = None          # set when job is not completed yet
    cleaned_transactions: List[CleanedTransaction]
    flagged_anomalies: List[FlaggedAnomaly]
    category_breakdown: List[CategoryBreakdownItem]
    summary: Optional[SummaryOut] = None
