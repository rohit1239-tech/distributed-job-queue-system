
from celery import Celery

from app.core.config import settings


celery_app = Celery(
    "distributed_job_queue",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.worker.tasks"],
)


celery_app.conf.update(
    # Task execution settings
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Reliability
    task_acks_late=True,
    task_reject_on_worker_lost=True,

    # Worker behavior
    worker_prefetch_multiplier=1,

    # Task tracking
    task_track_started=True,

    # Result expiration
    result_expires=3600,

    # Task routing
    task_routes={
        "app.worker.tasks.*": {"queue": "default"},
    },
)
