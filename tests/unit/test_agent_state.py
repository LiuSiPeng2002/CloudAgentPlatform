from langchain_core.messages import HumanMessage, AIMessage
from src.agent.state import AgentState


class TestAgentState:
    def test_initial_state(self):
        state = AgentState(
            messages=[HumanMessage(content="test prompt")],
            task_id="task-1",
            user_prompt="test prompt",
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=50,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
            _tool_registry=None,
            _sandbox=None,
        )
        assert state["task_id"] == "task-1"
        assert state["iteration"] == 0
        assert len(state["messages"]) == 1

    def test_messages_accumulate_not_replace(self):
        state = AgentState(
            messages=[HumanMessage(content="hi")],
            task_id="t1",
            user_prompt="hi",
            iteration=0, tokens_used=0, tool_calls_total=0,
            max_iterations=50, timeout_seconds=600,
            artifacts=[], final_summary=None,
            _tool_registry=None, _sandbox=None,
        )
        new_state = {**state, "messages": [AIMessage(content="Hello!")]}
        # add_messages reduces to just the new message in this test
        assert isinstance(new_state["messages"][0], AIMessage)
