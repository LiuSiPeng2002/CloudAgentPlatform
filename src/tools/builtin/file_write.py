from typing import Any

from src.tools.base import BaseTool
from src.tools.result import ToolResult


class FileWriteTool(BaseTool):
    name = "file_write"
    description = "Write content to a file in the sandbox workspace. Creates parent directories if needed."
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "File path relative to /workspace. Example: 'report.md'",
            },
            "content": {
                "type": "string",
                "description": "File content to write",
            },
        },
        "required": ["path", "content"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        path = kwargs["path"]
        content = kwargs["content"]
        success = await sandbox.write_file(task_id, path, content)
        return ToolResult(
            success=success,
            output=f"Written {len(content)} bytes to {path}" if success else f"Failed to write {path}",
        )
