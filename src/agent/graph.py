from langgraph.graph import StateGraph

from .state import AgentState
from .router import router
from .nodes import llm_node, tool_node


def build_agent_graph():
    """Build and compile the LangGraph agent state graph."""
    builder = StateGraph(AgentState)
    builder.add_node("llm_node", llm_node)
    builder.add_node("tool_node", tool_node)
    builder.set_entry_point("llm_node")
    builder.add_conditional_edges("llm_node", router)
    builder.add_edge("tool_node", "llm_node")
    return builder.compile()
