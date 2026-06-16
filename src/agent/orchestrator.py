from collections.abc import AsyncIterator

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.graph import build_agent_graph
from src.agent.state import AgentState
from src.agent.system_prompt import SYSTEM_PROMPT
from src.sandbox.manager import SandboxManager
from src.tools.registry import ToolRegistry

logger = structlog.get_logger(__name__)


class AgentOrchestrator:
    def __init__(self, tool_registry: ToolRegistry, sandbox: SandboxManager):
        self.tool_registry = tool_registry
        self.sandbox = sandbox
        self.graph = build_agent_graph()

    async def run(self, task_id: str, prompt: str, max_iterations: int = 50) -> dict:
        initial_state = AgentState(
            messages=[SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)],
            task_id=task_id,
            user_prompt=prompt,
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=max_iterations,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
            _tool_registry=self.tool_registry,
            _sandbox=self.sandbox,
        )
        config = {"configurable": {"thread_id": task_id}}
        final_state = await self.graph.ainvoke(initial_state, config=config)
        return final_state

    async def run_stream(self, task_id: str, prompt: str, max_iterations: int = 50) -> AsyncIterator[dict]:
        initial_state = AgentState(
            messages=[SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)],
            task_id=task_id,
            user_prompt=prompt,
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=max_iterations,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
            _tool_registry=self.tool_registry,
            _sandbox=self.sandbox,
        )
        config = {"configurable": {"thread_id": task_id}}

        async for event in self.graph.astream_events(initial_state, config=config, version="v2"):
            kind = event.get("event")

            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    yield {"type": "thinking", "delta": chunk.content}

            elif kind == "on_tool_start":
                yield {
                    "type": "tool_call",
                    "tool": event.get("name", "unknown"),
                    "input": event.get("data", {}).get("input", {}),
                }

            elif kind == "on_tool_end":
                output = event.get("data", {}).get("output", "")
                yield {
                    "type": "tool_result",
                    "tool": event.get("name", "unknown"),
                    "output": str(output)[:500],
                }

        yield {"type": "run_completed", "status": "completed"}
