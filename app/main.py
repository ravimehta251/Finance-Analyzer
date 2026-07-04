from fastapi import FastAPI
from app.database import engine, Base
from app.routers import jobs

# create all tables when the app starts
# this is fine for a small project / internship assignment
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Transaction Analyzer",
    description="Upload a CSV of bank transactions, get anomaly detection and AI-powered insights.",
    version="1.0.0",
)

# register our routes
app.include_router(jobs.router)


@app.get("/")
def root():
    return {"message": "Finance Transaction Analyzer API is running!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}
