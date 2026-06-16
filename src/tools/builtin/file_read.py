from typing import Any

from src.tools.base import BaseTool
from src.tools.result import ToolResult


class FileReadTool(BaseTool):
    name = "file_read"
    description = "Read contents of a file in the sandbox workspace."
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "File path relative to /workspace. Example: 'README.md'",
            },
        },
        "required": ["path"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        path = kwargs["path"]
        content = await sandbox.read_file(task_id, path)
        return ToolResult(success=True, output=content)
