from src.sandbox.manager import SandboxManager
from src.shared.database import async_session
from src.tools.builtin import BUILTIN_TOOLS
from src.tools.registry import ToolRegistry


async def get_db():
    async with async_session() as session:
        yield session


def get_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool_cls in BUILTIN_TOOLS:
        registry.register(tool_cls())
    return registry


def get_sandbox_manager() -> SandboxManager:
    return SandboxManager()
