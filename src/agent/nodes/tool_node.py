import time

import structlog
from langchain_core.messages import ToolMessage

from src.agent.state import AgentState
from src.agent.context import tool_registry_ctx, sandbox_ctx

logger = structlog.get_logger(__name__)


async def tool_node(state: AgentState) -> dict:
    last_message = state["messages"][-1]
    tool_calls = last_message.tool_calls
    tool_registry = tool_registry_ctx.get()
    sandbox = sandbox_ctx.get()

    if not tool_calls:
        return {"messages": []}

    results = []
    for tc in tool_calls:
        # Normalize tool call access
        if isinstance(tc, dict):
            tool_name = tc.get("name", "unknown")
            tool_args = tc.get("args", {})
            tool_call_id = tc.get("id", "unknown")
        else:
            tool_name = tc.get("name", getattr(tc, "name", "unknown"))
            tool_args = tc.get("args", getattr(tc, "args", {}))
            tool_call_id = tc.get("id", getattr(tc, "id", "unknown"))

        start = time.monotonic()
        try:
            result = await tool_registry.execute(tool_name, sandbox, state["task_id"], **tool_args)
            output = result.output if result.success else f"Error: {result.error or result.output}"
        except KeyError:
            output = f"Tool '{tool_name}' not found. Available: {list(tool_registry._tools.keys())}"
            logger.error("tool_not_found", tool_name=tool_name)
        except Exception as e:
            output = f"Tool execution failed: {e}"
            logger.error("tool_execution_error", tool_name=tool_name, error=str(e))

        duration_ms = int((time.monotonic() - start) * 1000)
        logger.info("tool_executed", tool_name=tool_name, duration_ms=duration_ms, task_id=state["task_id"])

        results.append(ToolMessage(content=output, tool_call_id=tool_call_id, name=tool_name))

    return {
        "messages": results,
        "tool_calls_total": state["tool_calls_total"] + len(tool_calls),
    }
