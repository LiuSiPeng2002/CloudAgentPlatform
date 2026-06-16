from typing import Any

from src.tools.base import BaseTool
from src.tools.result import ToolResult


class FileListTool(BaseTool):
    name = "file_list"
    description = "List files and directories in the sandbox workspace."
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Directory path relative to /workspace. Default: '.'",
            },
            "depth": {
                "type": "integer",
                "description": "Max depth for recursive listing. Default: 2",
            },
        },
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        path = kwargs.get("path", ".")
        depth = kwargs.get("depth", 2)
        cmd = f"find '{path}' -maxdepth {depth} -not -path '*/\\\\.*' -not -path '*/node_modules/*' | head -200"
        result = await sandbox.exec_command(task_id=task_id, cmd=cmd)
        return ToolResult(
            success=result["success"],
            output=result["output"],
            exit_code=result.get("exit_code", 0),
        )
