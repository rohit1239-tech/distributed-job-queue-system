import csv
import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from app.models.job import Job, JobStatus
from app.worker.celery_app import celery_app
from app.worker.database import WorkerSessionLocal
from app.worker.job_service import update_job_status

logger = logging.getLogger(__name__)

REPORTS_DIR = Path("/app/reports")


def generate_csv_report(job: Job) -> dict:
    payload = job.payload

    filename = payload["filename"]
    columns = payload["columns"]
    rows = payload["rows"]

    report_dir = REPORTS_DIR / str(job.user_id) / str(job.id)
    report_dir.mkdir(parents=True, exist_ok=True)

    report_path = report_dir / filename

    with report_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=columns,
        )
        writer.writeheader()
        writer.writerows(rows)

    return {
        "filename": filename,
        "download_url": f"/api/v1/jobs/{job.id}/download",
        "row_count": len(rows),
        "file_size_bytes": report_path.stat().st_size,
        "content_type": "text/csv",
    }


@celery_app.task(
    bind=True,
    name="app.worker.tasks.execute_job",
    max_retries=10,
)
def execute_job(self, job_id: str):
    db = WorkerSessionLocal()

    try:
        parsed_job_id = UUID(job_id)
        job = db.get(Job, parsed_job_id)

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        if job.status == JobStatus.CANCELLED:
            return {
                "job_id": job_id,
                "status": JobStatus.CANCELLED.value,
            }

        update_job_status(
            db,
            parsed_job_id,
            JobStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
        )

        job = db.get(Job, parsed_job_id)

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        if job.status == JobStatus.CANCELLED:
            return {
                "job_id": job_id,
                "status": JobStatus.CANCELLED.value,
            }

        if job.task_name == "add_numbers":
            result = {
                "result": job.payload["a"] + job.payload["b"]
            }

        elif job.task_name == "multiply_numbers":
            result = {
                "result": job.payload["a"] * job.payload["b"]
            }

        elif job.task_name == "generate_csv_report":
            result = generate_csv_report(job)

        else:
            raise ValueError(f"Unsupported task: {job.task_name}")

        update_job_status(
            db,
            parsed_job_id,
            JobStatus.COMPLETED,
            result=result,
            completed_at=datetime.now(timezone.utc),
        )

        return {
            "job_id": job_id,
            "status": JobStatus.COMPLETED.value,
            "result": result,
        }

    except Exception as exc:
        db.rollback()

        parsed_job_id = UUID(job_id)
        job = db.get(Job, parsed_job_id)

        if job is None:
            raise ValueError(f"Job {job_id} not found") from exc

        if job.status == JobStatus.CANCELLED:
            return {
                "job_id": job_id,
                "status": JobStatus.CANCELLED.value,
            }

        if self.request.retries < job.max_retries:
            next_retry_count = self.request.retries + 1

            job.retry_count = next_retry_count
            job.status = JobStatus.RETRYING
            job.error_message = str(exc)[:2000]
            job.updated_at = datetime.now(timezone.utc)
            db.commit()

            raise self.retry(
                exc=exc,
                countdown=min(2 ** next_retry_count, 300),
                max_retries=job.max_retries,
            )

        update_job_status(
            db,
            parsed_job_id,
            JobStatus.FAILED,
            error_message=str(exc)[:2000],
            completed_at=datetime.now(timezone.utc),
        )

        logger.exception("Job %s failed permanently", job_id)
        raise

    finally:
        db.close()
