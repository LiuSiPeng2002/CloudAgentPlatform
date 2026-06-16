import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import AgentRun, Task
from src.shared.exceptions import TaskNotFoundError
from src.shared.types import RunStatus, TaskStatus

logger = structlog.get_logger(__name__)


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(
        self,
        prompt: str,
        user_id: str = "default",
        max_iterations: int = 50,
        timeout_seconds: int = 600,
        priority: int = 0,
    ) -> Task:
        task = Task(
            user_id=user_id,
            prompt=prompt,
            priority=priority,
            max_iterations=max_iterations,
            timeout_seconds=timeout_seconds,
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        logger.info("task_created", task_id=str(task.id))
        return task

    async def get_task(self, task_id: uuid.UUID) -> Task:
        task = await self.db.get(Task, task_id)
        if task is None:
            raise TaskNotFoundError(f"Task {task_id} not found")
        return task

    async def list_tasks(
        self,
        user_id: str | None = None,
        status: TaskStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Task]:
        stmt = select(Task)
        if user_id:
            stmt = stmt.where(Task.user_id == user_id)
        if status:
            stmt = stmt.where(Task.status == status)
        stmt = stmt.order_by(Task.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def cancel_task(self, task_id: uuid.UUID) -> Task:
        task = await self.get_task(task_id)
        if task.status in (TaskStatus.PENDING, TaskStatus.RUNNING):
            task.status = TaskStatus.CANCELLED
            task.updated_at = datetime.now(UTC)
            await self.db.commit()
            logger.info("task_cancelled", task_id=str(task_id))
        return task

    async def create_agent_run(self, task_id: uuid.UUID) -> AgentRun:
        task = await self.get_task(task_id)
        run = AgentRun(task_id=task.id, status=RunStatus.QUEUED)
        self.db.add(run)
        task.status = TaskStatus.RUNNING
        task.current_run_id = run.id
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def complete_agent_run(
        self,
        run_id: uuid.UUID,
        tokens_used: int = 0,
        error_message: str | None = None,
        result_summary: str | None = None,
    ) -> AgentRun:
        run = await self.db.get(AgentRun, run_id)
        if run is None:
            raise TaskNotFoundError(f"AgentRun {run_id} not found")
        run.tokens_used = tokens_used
        run.completed_at = datetime.now(UTC)
        if result_summary:
            run.langgraph_state = {"result": result_summary}
        if error_message:
            run.status = RunStatus.FAILED
            run.error_message = error_message
            task = await self.db.get(Task, run.task_id)
            if task:
                task.status = TaskStatus.FAILED
        else:
            run.status = RunStatus.COMPLETED
            task = await self.db.get(Task, run.task_id)
            if task:
                task.status = TaskStatus.COMPLETED
        await self.db.commit()
        return run
