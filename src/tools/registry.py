from typing import Any

import structlog

from .base import BaseTool

logger = structlog.get_logger(__name__)


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool
        logger.info("tool_registered", name=tool.name)

    def get(self, name: str) -> BaseTool:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not found. Available: {list(self._tools.keys())}")
        return self._tools[name]

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]

    def as_openai_tools(self) -> list[dict[str, Any]]:
        return [t.to_openai_schema() for t in self._tools.values()]

    async def execute(self, name: str, sandbox: Any, task_id: str, **kwargs: Any) -> Any:
        tool = self.get(name)
        return await tool.execute(sandbox, task_id, **kwargs)
