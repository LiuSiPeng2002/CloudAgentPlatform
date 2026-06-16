from typing import Any

from src.tools.base import BaseTool
from src.tools.result import ToolResult


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Search the web for information. Returns search result snippets."
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query. Example: 'Python asyncio best practices'",
            },
        },
        "required": ["query"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        query = kwargs["query"]
        cmd = (
            f"curl -s 'https://lite.duckduckgo.com/lite/?q={query}' "
            "| grep -E '<a.*class=.result-link|class=.result-snippet' "
            "| sed 's/<[^>]*>//g' | head -30"
        )
        result = await sandbox.exec_command(task_id=task_id, cmd=cmd, timeout=30)
        return ToolResult(
            success=result["success"],
            output=result["output"].strip() or "No results found.",
        )
