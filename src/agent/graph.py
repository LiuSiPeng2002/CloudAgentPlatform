from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph

from .nodes import llm_node, tool_node
from .router import router
from .state import AgentState


def build_agent_graph():
    """Build and compile the LangGraph agent state graph with in-memory checkpointer."""
    builder = StateGraph(AgentState)
    builder.add_node("llm_node", llm_node)
    builder.add_node("tool_node", tool_node)
    builder.set_entry_point("llm_node")
    builder.add_conditional_edges("llm_node", router)
    builder.add_edge("tool_node", "llm_node")
    return builder.compile(checkpointer=MemorySaver())
