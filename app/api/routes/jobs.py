
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.redis import publish_job_update
from app.models.job import Job, JobStatus
from app.models.user import User
from app.schemas.job import JobCreate, JobResponse, JobListResponse
from app.worker.tasks import execute_job


router = APIRouter(prefix="/jobs", tags=["Jobs"])

REPORTS_DIR = Path("/app/reports")


@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_job(
    job_data: JobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = Job(
        user_id=current_user.id,
        task_name=job_data.task_name,
        payload=job_data.payload,
        priority=job_data.priority,
        max_retries=job_data.max_retries,
        scheduled_at=job_data.scheduled_at,
        status=(
            JobStatus.PENDING
            if job_data.scheduled_at
            else JobStatus.QUEUED
        ),
    )

    db.add(job)
    await db.commit()
    await db.refresh(job)

    try:
        task = execute_job.apply_async(
            args=[str(job.id)],
            eta=job.scheduled_at if job.scheduled_at else None,
        )

        job.celery_task_id = task.id
        await db.commit()
        await db.refresh(job)

        publish_job_update(
            str(job.id),
            {
                "job_id": str(job.id),
                "status": job.status.value,
                "event": "job_created",
            },
        )

    except Exception as exc:
        job.status = JobStatus.FAILED
        job.error_message = f"Failed to enqueue job: {str(exc)}"
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Job could not be submitted to the worker",
        )

    return job


@router.get("/{job_id}/download")
async def download_job_report(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Job).where(
            Job.id == job_id,
            Job.user_id == current_user.id,
        )
    )

    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    if job.task_name != "generate_csv_report":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This job does not contain a CSV report",
        )

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report is not ready for download",
        )

    filename = (job.result or {}).get("filename")

    if (
        not isinstance(filename, str)
        or not filename
        or Path(filename).name != filename
        or not filename.lower().endswith(".csv")
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report file information is unavailable",
        )

    report_path = (
        REPORTS_DIR
        / str(job.user_id)
        / str(job.id)
        / filename
    )

    if not report_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report file not found",
        )

    return FileResponse(
        path=report_path,
        media_type="text/csv",
        filename=filename,
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Job).where(
            Job.id == job_id,
            Job.user_id == current_user.id,
        )
    )

    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return job


@router.get("", response_model=JobListResponse)
async def list_jobs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    job_status: JobStatus | None = None,
    task_name: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Job).where(Job.user_id == current_user.id)

    if job_status is not None:
        query = query.where(Job.status == job_status)

    if task_name is not None:
        query = query.where(Job.task_name == task_name)

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    jobs_query = (
        query
        .order_by(desc(Job.created_at))
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(jobs_query)
    jobs = result.scalars().all()

    return {
        "jobs": jobs,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.patch("/{job_id}/cancel", response_model=JobResponse)
async def cancel_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Job).where(
            Job.id == job_id,
            Job.user_id == current_user.id,
        )
    )

    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    if job.status not in [
        JobStatus.PENDING,
        JobStatus.QUEUED,
        JobStatus.RETRYING,
    ]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel a job with status {job.status.value}",
        )

    job.status = JobStatus.CANCELLED
    job.error_message = "Job cancelled by user"
    job.completed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(job)

    publish_job_update(
        str(job.id),
        {
            "job_id": str(job.id),
            "status": job.status.value,
            "event": "job_cancelled",
            "error_message": job.error_message,
        },
    )

    if job.celery_task_id:
        try:
            execute_job.app.control.revoke(
                job.celery_task_id,
                terminate=False,
            )
        except Exception:
            pass

    return job
