from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)           # original uploaded file name
    status = Column(String, default="pending")          # pending, processing, completed, failed
    row_count = Column(Integer, nullable=True)          # number of rows processed from CSV
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    error_message = Column(Text, nullable=True)         # if something goes wrong, store error here

    # relationships
    transactions = relationship("Transaction", back_populates="job")
    summary = relationship("JobSummary", back_populates="job", uselist=False)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)

    # raw / cleaned transaction fields
    transaction_id = Column(String, nullable=True)
    account_id = Column(String, nullable=True)
    date = Column(String, nullable=True)               # storing as string to keep things simple
    merchant = Column(String, nullable=True)
    amount = Column(Float, nullable=True)
    currency = Column(String, nullable=True)
    category = Column(String, nullable=True)
    status = Column(String, nullable=True)

    # notes field from the CSV
    notes = Column(Text, nullable=True)

    # anomaly flag
    is_anomaly = Column(Boolean, default=False)
    anomaly_reason = Column(String, nullable=True)

    # llm flag - if gemini failed to classify category
    llm_failed = Column(Boolean, default=False)

    job = relationship("Job", back_populates="transactions")


class JobSummary(Base):
    __tablename__ = "job_summaries"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True)

    total_spend_inr = Column(Float, default=0.0)
    total_spend_usd = Column(Float, default=0.0)
    top_merchants = Column(Text, nullable=True)        # storing as JSON string
    anomaly_count = Column(Integer, default=0)
    narrative = Column(Text, nullable=True)            # gemini generated narrative
    risk_level = Column(String, nullable=True)         # Low, Medium, High

    job = relationship("Job", back_populates="summary")
