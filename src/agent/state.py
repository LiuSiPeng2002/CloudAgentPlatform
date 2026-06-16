from typing import Annotated, Any, Sequence, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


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
