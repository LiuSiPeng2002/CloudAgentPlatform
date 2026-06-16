"""Local sandbox that executes commands directly on the host machine without Docker.
Used for development when Docker sandbox is unavailable."""

import asyncio
import locale
import os
import tempfile
import time
import structlog

logger = structlog.get_logger(__name__)

MAX_OUTPUT = 20_000


class LocalSandbox:
    """A sandbox that runs commands directly using subprocess in a temp workspace."""

    def __init__(self):
        self._workspaces: dict[str, str] = {}

    def _get_workspace(self, task_id: str) -> str:
        if task_id not in self._workspaces:
            self._workspaces[task_id] = tempfile.mkdtemp(prefix=f"agent-{task_id[:8]}-")
            logger.info("local_workspace_created", task_id=task_id, path=self._workspaces[task_id])
        return self._workspaces[task_id]

    async def exec_command(
        self,
        task_id: str,
        cmd: str,
        timeout: int = 60,
        env: dict[str, str] | None = None,
        workdir: str | None = None,
    ) -> dict:
        workspace = self._get_workspace(task_id)
        cwd = os.path.join(workspace, workdir.lstrip("/")) if workdir else workspace
        os.makedirs(cwd, exist_ok=True)

        start = time.monotonic()
        try:
            proc = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                cwd=cwd,
                env={
                    **os.environ,
                    "PYTHONIOENCODING": "utf-8",
                    "LANG": "en_US.UTF-8",
                    "LC_ALL": "en_US.UTF-8",
                    **(env or {}),
                },
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            # Use system encoding (e.g. GBK on Chinese Windows) for correct output
            sys_enc = locale.getpreferredencoding()
            output = stdout.decode(sys_enc, errors="replace")

            if len(output) > MAX_OUTPUT:
                truncated = len(output) - MAX_OUTPUT
                output = output[:MAX_OUTPUT] + f"\n\n... (输出已截断，省略了 {truncated} 字符)"

            duration_ms = int((time.monotonic() - start) * 1000)
            return {
                "success": proc.returncode == 0,
                "output": output,
                "exit_code": proc.returncode or 0,
                "duration_ms": duration_ms,
            }
        except asyncio.TimeoutError:
            return {
                "success": False,
                "output": f"命令超时（>{timeout}s），请简化命令或拆分步骤。",
                "exit_code": -1,
                "duration_ms": int((time.monotonic() - start) * 1000),
                "error": "timeout",
            }

    async def read_file(self, task_id: str, path: str) -> str:
        workspace = self._get_workspace(task_id)
        filepath = os.path.join(workspace, path.lstrip("/"))
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            if len(content) > MAX_OUTPUT:
                content = content[:MAX_OUTPUT] + "\n\n... (文件过大，已截断)"
            return content
        except FileNotFoundError:
            return f"Error: file not found: {path}"
        except Exception as e:
            return f"Error reading file: {e}"

    async def write_file(self, task_id: str, path: str, content: str) -> bool:
        workspace = self._get_workspace(task_id)
        filepath = os.path.join(workspace, path.lstrip("/"))
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        except Exception as e:
            logger.error("write_file_failed", path=path, error=str(e))
            return False

    async def destroy(self, task_id: str) -> None:
        workspace = self._workspaces.pop(task_id, None)
        if workspace:
            import shutil
            try:
                shutil.rmtree(workspace, ignore_errors=True)
                logger.info("local_workspace_cleaned", task_id=task_id)
            except Exception:
                pass
