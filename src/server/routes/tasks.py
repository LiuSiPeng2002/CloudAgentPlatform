import asyncio
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import AgentRun
from src.server.dependencies import get_db
from src.services.task_service import TaskService
from src.shared.exceptions import TaskNotFoundError
from src.shared.types import TaskStatus


async def _run_agent_background(task_id: str, prompt: str, max_iterations: int):
    """Run agent as async background task on the server's event loop."""
    from src.shared.database import async_session
    from src.sandbox.local import LocalSandbox
    from src.tools.registry import ToolRegistry
    from src.tools.builtin import BUILTIN_TOOLS
    from src.agent.orchestrator import AgentOrchestrator
    import structlog
    logger = structlog.get_logger(__name__)

    tuid = uuid.UUID(task_id)
    async with async_session() as db:
        svc = TaskService(db)
        run = await svc.create_agent_run(tuid)

    sandbox = LocalSandbox()
    registry = ToolRegistry()
    for tc in BUILTIN_TOOLS:
        registry.register(tc())
    orch = AgentOrchestrator(registry, sandbox)

    try:
        final = await orch.run(task_id=task_id, prompt=prompt, max_iterations=max_iterations)
        tokens = final.get("tokens_used", 0)
        result = ""
        for msg in reversed(final.get("messages", [])):
            content = getattr(msg, "content", None)
            tool_calls = getattr(msg, "tool_calls", None)
            if content and not tool_calls:
                result = content
                break
        async with async_session() as db:
            svc = TaskService(db)
            await svc.complete_agent_run(run.id, tokens_used=tokens, result_summary=result[:5000] if result else None)
        logger.info("agent_task_completed", task_id=task_id, tokens_used=tokens)
    except Exception as e:
        logger.error("agent_task_failed", task_id=task_id, error=str(e))
        async with async_session() as db:
            svc = TaskService(db)
            await svc.complete_agent_run(run.id, error_message=str(e))
    finally:
        await sandbox.destroy(task_id)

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
    # Run agent as background coroutine on the same event loop
    asyncio.create_task(_run_agent_background(str(task.id), task.prompt, task.max_iterations))
    return {
        "task_id": str(task.id),
        "status": task.status,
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
                "status": t.status,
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

    # Fetch the latest run to include results
    result = None
    tokens_used = 0
    if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
        stmt = select(AgentRun).where(
            AgentRun.task_id == task.id
        ).order_by(AgentRun.created_at.desc()).limit(1)
        run_result = await db.execute(stmt)
        latest_run = run_result.scalar_one_or_none()
        if latest_run:
            tokens_used = latest_run.tokens_used
            if latest_run.langgraph_state and "result" in (latest_run.langgraph_state or {}):
                result = latest_run.langgraph_state["result"]
            elif latest_run.error_message:
                result = f"Error: {latest_run.error_message}"

    return {
        "task_id": str(task.id),
        "prompt": task.prompt,
        "status": task.status,
        "priority": task.priority,
        "max_iterations": task.max_iterations,
        "timeout_seconds": task.timeout_seconds,
        "current_run_id": str(task.current_run_id) if task.current_run_id else None,
        "tokens_used": tokens_used,
        "result": result,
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
    return {"task_id": str(task.id), "status": task.status}
