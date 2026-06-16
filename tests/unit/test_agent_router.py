from langchain_core.messages import AIMessage, HumanMessage
from src.agent.state import AgentState
from src.agent.router import router


def _make_state(iteration=0, max_iterations=50, tool_calls=None):
    msg = AIMessage(content="ok")
    if tool_calls:
        msg.tool_calls = tool_calls
        msg.content = ""
    return AgentState(
        messages=[HumanMessage(content="hi"), msg],
        task_id="t1",
        user_prompt="hi",
        iteration=iteration,
        tokens_used=0,
        tool_calls_total=0,
        max_iterations=max_iterations,
        timeout_seconds=600,
        artifacts=[],
        final_summary=None,
        _tool_registry=None,
        _sandbox=None,
    )


class TestRouter:
    def test_tool_calls_route_to_tool_node(self):
        state = _make_state(tool_calls=[{"id": "c1", "name": "bash", "args": {}}])
        assert router(state) == "tool_node"

    def test_no_tool_calls_ends(self):
        state = _make_state(tool_calls=None)
        assert router(state) == "__end__"

    def test_max_iterations_exceeded_ends(self):
        state = _make_state(iteration=50, max_iterations=50, tool_calls=[{"id": "c1", "name": "bash", "args": {}}])
        assert router(state) == "__end__"
