from typing import Any

import httpx

from src.tools.base import BaseTool
from src.tools.result import ToolResult


class WebFetchTool(BaseTool):
    name = "web_fetch"
    description = "Fetch content from a URL. Returns the response body as text."
    parameters = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL to fetch. Example: 'https://example.com'",
            },
        },
        "required": ["url"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        url = kwargs["url"]
        try:
            async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "CloudAgent/1.0"})
                response.raise_for_status()
                text = response.text[:15_000]
                return ToolResult(success=True, output=text)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
