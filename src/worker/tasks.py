import asyncio
import uuid

import structlog

from src.agent.orchestrator import AgentOrchestrator
from src.sandbox.manager import SandboxManager
from src.sandbox.local import LocalSandbox
from src.services.task_service import TaskService
from src.shared.database import async_session
from src.tools.builtin import BUILTIN_TOOLS
from src.tools.registry import ToolRegistry
from src.worker.celery_app import celery_app

logger = structlog.get_logger(__name__)


def _get_registry():
    r = ToolRegistry()
    for tc in BUILTIN_TOOLS:
        r.register(tc())
    return r


@celery_app.task(bind=True, max_retries=0)
def run_agent_task(self, task_id: str, prompt: str, max_iterations: int = 50):
    async def _run():
        tuid = uuid.UUID(task_id)
        async with async_session() as db:
            svc = TaskService(db)
            run = await svc.create_agent_run(tuid)

        # Use LocalSandbox (Docker sandbox requires pre-built image on VM)
        sandbox = LocalSandbox()

        registry = _get_registry()
        orch = AgentOrchestrator(registry, sandbox)

        try:
            final = await orch.run(
                task_id=task_id, prompt=prompt, max_iterations=max_iterations
            )
            tokens = final.get("tokens_used", 0)
            # Extract final answer from last AI message
            result = ""
            for msg in reversed(final.get("messages", [])):
                if hasattr(msg, "content") and msg.content and not hasattr(msg, "tool_calls"):
                    result = msg.content
                    break
                if not hasattr(msg, "tool_calls") and hasattr(msg, "content") and msg.content:
                    result = msg.content
                    break
            async with async_session() as db:
                svc = TaskService(db)
                await svc.complete_agent_run(run.id, tokens_used=tokens, result_summary=result[:5000])
            await sandbox.destroy(task_id)
            logger.info("agent_task_completed", task_id=task_id, tokens_used=tokens)
        except Exception as e:
            logger.error("agent_task_failed", task_id=task_id, error=str(e))
            async with async_session() as db:
                svc = TaskService(db)
                await svc.complete_agent_run(run.id, error_message=str(e))
            await sandbox.destroy(task_id)
            raise

    asyncio.run(_run())
