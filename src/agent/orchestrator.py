from collections.abc import AsyncIterator

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.context import tool_registry_ctx, sandbox_ctx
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

    def _make_state(self, task_id: str, prompt: str, max_iterations: int) -> AgentState:
        return AgentState(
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
        )

    async def run(self, task_id: str, prompt: str, max_iterations: int = 50) -> dict:
        tool_registry_ctx.set(self.tool_registry)
        sandbox_ctx.set(self.sandbox)
        initial_state = self._make_state(task_id, prompt, max_iterations)
        config = {"configurable": {"thread_id": task_id}}
        final_state = await self.graph.ainvoke(initial_state, config=config)
        return final_state

    async def run_stream(self, task_id: str, prompt: str, max_iterations: int = 50) -> AsyncIterator[dict]:
        tool_registry_ctx.set(self.tool_registry)
        sandbox_ctx.set(self.sandbox)
        initial_state = self._make_state(task_id, prompt, max_iterations)
        config = {"configurable": {"thread_id": task_id}}

        async for event in self.graph.astream_events(initial_state, config=config, version="v2"):
            kind = event.get("event")
            name = event.get("name", "")

            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    yield {"type": "thinking", "delta": chunk.content}

            # LangGraph v2 uses on_chain_start/end for tool_node (NOT on_tool_start/end)
            elif kind == "on_chain_start" and name == "tool_node":
                data = event.get("data", {})
                inp = data.get("input", {})
                messages = inp.get("messages", [])
                # Get last AI message's tool calls
                if messages:
                    last_msg = messages[-1]
                    tool_calls = getattr(last_msg, "tool_calls", None)
                    if tool_calls:
                        for tc in tool_calls:
                            tc_name = tc.get("name", "?") if isinstance(tc, dict) else getattr(tc, "name", "?")
                            tc_args = tc.get("args", {}) if isinstance(tc, dict) else getattr(tc, "args", {})
                            yield {
                                "type": "tool_call",
                                "tool": tc_name,
                                "input": tc_args,
                            }

            elif kind == "on_chain_end" and name == "tool_node":
                data = event.get("data", {})
                output = data.get("output", {})
                messages = output.get("messages", [])
                for msg in messages:
                    msg_type = getattr(msg, "type", "") if hasattr(msg, "type") else msg.get("type", "")
                    if msg_type == "tool" or hasattr(msg, "name"):
                        content = getattr(msg, "content", "") if hasattr(msg, "content") else msg.get("content", "")
                        yield {
                            "type": "tool_result",
                            "tool": getattr(msg, "name", "?") if hasattr(msg, "name") else msg.get("name", "?"),
                            "output": str(content)[:800],
                        }

        yield {"type": "run_completed", "status": "completed"}
