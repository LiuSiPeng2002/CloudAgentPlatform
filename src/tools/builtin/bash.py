from typing import Any

from src.tools.base import BaseTool
from src.tools.result import ToolResult


class BashTool(BaseTool):
    name = "bash_exec"
    description = "Execute a bash command in the sandbox. Use for git, file operations, running scripts, etc."
    parameters = {
        "type": "object",
        "properties": {
            "cmd": {
                "type": "string",
                "description": "The bash command to execute. Example: 'ls -la'",
            },
            "workdir": {
                "type": "string",
                "description": "Working directory. Default: /workspace",
            },
        },
        "required": ["cmd"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        cmd = kwargs["cmd"]
        workdir = kwargs.get("workdir", "/workspace")
        timeout = kwargs.get("timeout", 60)
        result = await sandbox.exec_command(
            task_id=task_id, cmd=cmd, timeout=timeout, workdir=workdir
        )
        return ToolResult(
            success=result["success"],
            output=result["output"],
            exit_code=result.get("exit_code", 0),
            duration_ms=result.get("duration_ms", 0),
            error=result.get("error"),
        )
