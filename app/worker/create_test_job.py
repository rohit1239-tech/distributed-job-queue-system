
import asyncio

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.job import Job
from app.models.user import User


async def main():
    async with AsyncSessionLocal() as db:
        user = await db.scalar(select(User).limit(1))

        if user is None:
            print("No user found. Register a user first.")
            return

        job = Job(
            user_id=user.id,
            task_name="invalid_task",
            payload={},
            priority=5,
            max_retries=3,
        )

        db.add(job)
        await db.commit()
        await db.refresh(job)

        print("Test Job ID:", job.id)


asyncio.run(main())
