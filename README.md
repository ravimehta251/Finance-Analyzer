# Finance Transaction Analyzer

A FastAPI backend that lets you upload a bank transaction CSV, cleans the data, detects anomalies, classifies transaction categories using Gemini AI, and generates a spending summary.

---

## Tech Stack

- **FastAPI** - API framework
- **PostgreSQL** - Database
- **SQLAlchemy** - ORM
- **Alembic** - DB migrations (optional, tables auto-create on startup)
- **Celery** - Background task queue
- **Redis** - Celery broker
- **Pandas** - CSV processing
- **Gemini 1.5 Flash** - AI category classification and summary
- **Docker / Docker Compose** - Containerization

---

## Setup

### 1. Clone and enter the project
```bash
cd backend
```

### 2. Create a `.env` file
```bash
cp .env.example .env
```
Edit `.env` and add your Gemini API key:
```
GEMINI_API_KEY=your_actual_key_here
```

Get a free Gemini API key at: https://aistudio.google.com/app/apikey

---

## Running with Docker (recommended)

Make sure Docker Desktop is running, then:

```bash
docker compose up --build
```

This starts:
- `postgres` on port 5432
- `redis` on port 6379
- `api` (FastAPI) on port 8000
- `celery_worker` in the background

To stop:
```bash
docker compose down
```

To stop and delete volumes (wipes DB):
```bash
docker compose down -v
```

---

## Running Locally (without Docker)

Install dependencies:
```bash
pip install -r requirements.txt
```

Start Redis locally (or use Docker just for Redis):
```bash
docker run -d -p 6379:6379 redis:7
```

Start PostgreSQL locally or update `.env` with your connection string.

Start the API:
```bash
uvicorn app.main:app --reload
```

Start the Celery worker:
```bash
celery -A app.worker.celery_worker.celery_app worker --loglevel=info
```

---

## API Endpoints

### Upload a CSV
```bash
curl -X POST http://localhost:8000/jobs/upload \ -F "file=@transactions.csv"
```
Response:
```json
{"job_id": 1, "message": "File uploaded. Processing started."}
```

---

### Check Job Status
```bash
curl http://localhost:8000/jobs/1/status
```
Response (while processing):
```json
{"job_id": 1, "status": "processing", "filename": "transactions.csv", "created_at": "...", "summary": null}
```
Response (when completed):
```json
{
  "job_id": 1,
  "status": "completed",
  "filename": "transactions.csv",
  "created_at": "...",
  "summary": {
    "total_spend_inr": 15000.0,
    "total_spend_usd": 200.0,
    "top_merchants": "[\"Amazon\", \"Swiggy\"]",
    "anomaly_count": 3,
    "narrative": "...",
    "risk_level": "Medium"
  }
}
```

---

### Get Full Results
```bash
curl http://localhost:8000/jobs/1/results
```
Returns all cleaned transactions, anomalies list, and summary.

---

### List All Jobs
```bash
curl http://localhost:8000/jobs
```

Filter by status:
```bash
curl "http://localhost:8000/jobs?status=completed"
curl "http://localhost:8000/jobs?status=pending"
curl "http://localhost:8000/jobs?status=failed"
```

---

## Expected CSV Format

Your CSV should have these columns (column names are case-insensitive):

| Column | Description |
|---|---|
| transaction_id | Unique ID for the transaction |
| account_id | The account it belongs to |
| date | Transaction date |
| merchant | Merchant name |
| amount | Amount (can have $ prefix) |
| currency | INR or USD |
| category | Category (can be empty — Gemini will fill it) |
| status | Transaction status |

---

## Project Structure

```
backend/
  app/
    main.py           # FastAPI app entry point
    database.py       # DB connection and session
    models.py         # SQLAlchemy models
    schemas.py        # Pydantic schemas
    routers/
      jobs.py         # All API endpoints
    services/
      csv_service.py      # CSV reading and cleaning
      anomaly_service.py  # Anomaly detection logic
      llm_service.py      # Gemini API calls
    worker/
      celery_worker.py    # Celery app setup
      tasks.py            # Background task logic
    utils/
      helpers.py          # File upload helper
  uploads/            # Uploaded CSV files stored here
  Dockerfile
  docker-compose.yml
  requirements.txt
  .env.example
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| DATABASE_URL | postgresql://postgres:postgres@localhost:5432/financedb | PostgreSQL connection string |
| REDIS_URL | redis://localhost:6379/0 | Redis connection string |
| GEMINI_API_KEY | (required) | Your Google Gemini API key |

---

## Interactive API Docs

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
