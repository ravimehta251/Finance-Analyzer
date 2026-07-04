import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

# Redis URL - used as both broker and result backend
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# create the celery app
celery_app = Celery(
    "worker",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.worker.tasks"]  # tell celery where the tasks are
)

celery_app.conf.task_track_started = True
