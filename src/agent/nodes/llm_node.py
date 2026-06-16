import structlog
from langchain_core.messages import AIMessage, SystemMessage
from langchain_openai import ChatOpenAI

from src.agent.state import AgentState
from src.agent.system_prompt import SYSTEM_PROMPT
from src.agent.context import tool_registry_ctx
from src.shared.config import settings

logger = structlog.get_logger(__name__)


def _build_llm():
    return ChatOpenAI(
        model=settings.deepseek_model,
        openai_api_key=settings.deepseek_api_key.get_secret_value(),
        openai_api_base=settings.deepseek_base_url,
        temperature=0.0,
        max_tokens=4096,
    )


async def llm_node(state: AgentState) -> dict:
    tool_registry = tool_registry_ctx.get()
    llm = _build_llm()

    if tool_registry:
        llm_with_tools = llm.bind_tools(
            [t.to_openai_schema() for t in tool_registry._tools.values()]
        )
    else:
        llm_with_tools = llm

    messages = list(state["messages"])
    if not messages or not isinstance(messages[0], SystemMessage):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))

    try:
        response = await llm_with_tools.ainvoke(messages)
    except Exception as e:
        logger.error("llm_node_failed", error=str(e))
        return {
            "messages": [AIMessage(content=f"LLM call failed: {e}")],
        }

    new_tokens = state["tokens_used"]
    if hasattr(response, "response_metadata"):
        usage = response.response_metadata.get("token_usage", {})
        new_tokens += usage.get("total_tokens", 0)

    return {
        "messages": [response],
        "tokens_used": new_tokens,
        "iteration": state["iteration"] + 1,
    }
