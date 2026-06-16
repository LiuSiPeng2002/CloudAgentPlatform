import uuid

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.agent.orchestrator import AgentOrchestrator
from src.sandbox.manager import SandboxManager
from src.services.task_service import TaskService
from src.shared.database import async_session
from src.shared.types import TaskStatus
from src.tools.builtin import BUILTIN_TOOLS
from src.tools.registry import ToolRegistry

logger = structlog.get_logger(__name__)
ws_router = APIRouter(tags=["streaming"])


@ws_router.websocket("/tasks/{task_id}/stream")
async def task_stream(websocket: WebSocket, task_id: uuid.UUID):
    await websocket.accept()
    logger.info("ws_connected", task_id=str(task_id))

    try:
        async with async_session() as db:
            service = TaskService(db)
            try:
                task = await service.get_task(task_id)
                if task.status != TaskStatus.PENDING:
                    msg = f"Task is {task.status.value}, cannot stream"
                    await websocket.send_json({"type": "error", "message": msg})
                    await websocket.close()
                    return
            except Exception:
                await websocket.send_json({"type": "error", "message": "Task not found"})
                await websocket.close()
                return

        sandbox = SandboxManager()
        registry = ToolRegistry()
        for tool_cls in BUILTIN_TOOLS:
            registry.register(tool_cls())
        orchestrator = AgentOrchestrator(registry, sandbox)

        async with async_session() as db:
            service = TaskService(db)
            run = await service.create_agent_run(task_id)

        await websocket.send_json({
            "type": "run_started",
            "run_id": str(run.id),
            "timestamp": run.created_at.isoformat(),
        })

        try:
            async for event in orchestrator.run_stream(
                task_id=str(task_id),
                prompt=task.prompt,
                max_iterations=task.max_iterations,
            ):
                await websocket.send_json(event)

            async with async_session() as db:
                service = TaskService(db)
                await service.complete_agent_run(run.id)

        except Exception as e:
            logger.error("stream_error", task_id=str(task_id), error=str(e))
            await websocket.send_json({"type": "error", "message": str(e)})
            async with async_session() as db:
                service = TaskService(db)
                await service.complete_agent_run(run.id, error_message=str(e))

        finally:
            await sandbox.destroy(str(task_id))

    except WebSocketDisconnect:
        logger.info("ws_disconnected", task_id=str(task_id))
    except Exception as e:
        logger.error("ws_error", task_id=str(task_id), error=str(e))
