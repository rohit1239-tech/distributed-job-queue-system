
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.redis import publish_job_update
from app.models.job import Job, JobStatus


def update_job_status(
    db: Session,
    job_id: UUID,
    status: JobStatus,
    *,
    result: dict | None = None,
    error_message: str | None = None,
    started_at: datetime | None = None,
    completed_at: datetime | None = None,
) -> Job | None:
    """Update a job's status and related execution details."""

    job = db.get(Job, job_id)

    if job is None:
        return None

    job.status = status
    job.updated_at = datetime.now(timezone.utc)

    if result is not None:
        job.result = result

    if error_message is not None:
        job.error_message = error_message

    if started_at is not None:
        job.started_at = started_at

    if completed_at is not None:
        job.completed_at = completed_at

    db.commit()
    db.refresh(job)

    publish_job_update(
        str(job.id),
        {
            "job_id": str(job.id),
            "status": job.status.value,
            "result": job.result,
            "error_message": job.error_message,
            "updated_at": job.updated_at.isoformat(),
        },
    )

    return job
