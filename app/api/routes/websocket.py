from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import decode_access_token
from app.core.redis_subscriber import subscribe_to_job_updates
from app.models.job import Job
from app.models.user import User


router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/jobs/{job_id}")
async def job_updates_websocket(
    websocket: WebSocket,
    job_id: UUID,
):
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    payload = decode_access_token(token)

    if not payload or not payload.get("sub"):
        await websocket.close(code=1008)
        return

    try:
        user_id = UUID(payload["sub"])
    except (ValueError, TypeError):
        await websocket.close(code=1008)
        return

    async with AsyncSessionLocal() as db:
        user_result = await db.execute(
            select(User).where(
                User.id == user_id,
                User.is_active.is_(True),
            )
        )
        user = user_result.scalar_one_or_none()

        if user is None:
            await websocket.close(code=1008)
            return

        job_result = await db.execute(
            select(Job).where(
                Job.id == job_id,
                Job.user_id == user.id,
            )
        )
        job = job_result.scalar_one_or_none()

        if job is None:
            await websocket.close(code=1008)
            return

    await websocket.accept()

    try:
        await websocket.send_json(
            {
                "job_id": str(job_id),
                "status": job.status.value,
                "event": "connected",
            }
        )

        async for update in subscribe_to_job_updates(str(job_id)):
            await websocket.send_json(update)

    except WebSocketDisconnect:
        pass
    finally:
        pass
