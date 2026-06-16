from collections.abc import Sequence
from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    task_id: str
    user_prompt: str
    iteration: int
    tokens_used: int
    tool_calls_total: int
    max_iterations: int
    timeout_seconds: int
    artifacts: list[dict]
    final_summary: str | None
    _tool_registry: Any
    _sandbox: Any
