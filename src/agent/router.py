from typing import Literal

from .state import AgentState


def router(state: AgentState) -> Literal["tool_node", "__end__"]:
    last_message = state["messages"][-1]
    has_tool_calls = hasattr(last_message, "tool_calls") and last_message.tool_calls

    if not has_tool_calls:
        return "__end__"

    if state["iteration"] >= state["max_iterations"]:
        return "__end__"

    return "tool_node"
