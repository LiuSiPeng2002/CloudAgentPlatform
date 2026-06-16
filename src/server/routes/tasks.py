import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.server.dependencies import get_db
from src.services.task_service import TaskService
from src.shared.exceptions import TaskNotFoundError
from src.shared.types import TaskStatus
from src.worker.tasks import run_agent_task

tasks_router = APIRouter(tags=["tasks"])


class TaskCreateRequest(BaseModel):
    prompt: str = Field(..., description="自然语言任务描述")
    max_iterations: int = Field(50, ge=1, le=200)
    timeout_seconds: int = Field(600, ge=60, le=3600)


@tasks_router.post("/tasks", status_code=201)
async def create_task(req: TaskCreateRequest, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    task = await service.create_task(
        prompt=req.prompt,
        max_iterations=req.max_iterations,
        timeout_seconds=req.timeout_seconds,
    )
    run_agent_task.delay(
        task_id=str(task.id),
        prompt=task.prompt,
        max_iterations=task.max_iterations,
    )
    return {
        "task_id": str(task.id),
        "status": task.status.value,
        "created_at": task.created_at.isoformat(),
    }


@tasks_router.get("/tasks")
async def list_tasks(
    status: TaskStatus | None = None,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    service = TaskService(db)
    tasks = await service.list_tasks(status=status, limit=limit, offset=offset)
    return {
        "tasks": [
            {
                "task_id": str(t.id),
                "prompt": t.prompt[:200],
                "status": t.status.value,
                "priority": t.priority,
                "created_at": t.created_at.isoformat(),
                "updated_at": t.updated_at.isoformat(),
            }
            for t in tasks
        ],
        "total": len(tasks),
    }


@tasks_router.get("/tasks/{task_id}")
async def get_task(task_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    try:
        task = await service.get_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "task_id": str(task.id),
        "prompt": task.prompt,
        "status": task.status.value,
        "priority": task.priority,
        "max_iterations": task.max_iterations,
        "timeout_seconds": task.timeout_seconds,
        "current_run_id": str(task.current_run_id) if task.current_run_id else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


@tasks_router.delete("/tasks/{task_id}")
async def cancel_task(task_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    try:
        task = await service.cancel_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task_id": str(task.id), "status": task.status.value}
