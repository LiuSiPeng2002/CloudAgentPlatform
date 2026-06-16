import asyncio
import base64
import time
from typing import Any

import os

import docker
import structlog
from docker.errors import DockerException, NotFound

from src.shared.config import settings
from src.shared.exceptions import SandboxError

logger = structlog.get_logger(__name__)

SANDBOX_DEFAULTS = {
    "image": "cloud-agent/sandbox:latest",
    "cpu_limit": 2.0,
    "memory_limit": "4g",
    "pids_limit": 100,
    "network": "none",
    "command_timeout": 60,
}


class SandboxManager:
    """Manages Docker container lifecycle for agent task isolation."""

    def __init__(self):
        try:
            # Use DOCKER_HOST from settings if set, fall back to env
            docker_host = settings.docker_host
            if docker_host and docker_host != "unix:///var/run/docker.sock":
                os.environ.setdefault("DOCKER_HOST", docker_host)
            self._client = docker.from_env()
        except DockerException as e:
            raise SandboxError(f"Cannot connect to Docker daemon: {e}") from e
        self._active: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def _run_in_thread(self, fn, *args, **kwargs) -> Any:
        """Run a blocking callable in a thread to avoid blocking the event loop."""
        return await asyncio.to_thread(fn, *args, **kwargs)

    async def ensure_sandbox(self, task_id: str, image: str | None = None) -> dict[str, Any]:
        """Get or create a sandbox container for the given task."""
        # Check-and-reserve under lock using a placeholder to prevent races
        async with self._lock:
            if task_id in self._active:
                existing = self._active[task_id]
                if existing["container"] is not None:
                    return existing
            else:
                self._active[task_id] = {"container": None, "task_id": task_id}

        # Lock released — create the container (blocking call offloaded to thread)
        image = image or SANDBOX_DEFAULTS["image"]

        try:
            container = await self._run_in_thread(
                self._client.containers.run,
                image=image,
                command="sleep infinity",
                detach=True,
                remove=False,
                volumes={f"workspace-{task_id}": {"bind": "/workspace", "mode": "rw"}},
                network=SANDBOX_DEFAULTS["network"],
                cap_drop=["ALL"],
                security_opt=["no-new-privileges:true"],
                mem_limit=SANDBOX_DEFAULTS["memory_limit"],
                pids_limit=SANDBOX_DEFAULTS["pids_limit"],
                nano_cpus=int(SANDBOX_DEFAULTS["cpu_limit"] * 1e9),
                user="agent",
                labels={"cloud-agent-task": task_id},
            )
        except docker.errors.ImageNotFound:
            async with self._lock:
                self._active.pop(task_id, None)
            raise SandboxError(
                f"Sandbox image '{image}' not found. "
                "Build it with: docker build -f Dockerfile.sandbox -t cloud-agent/sandbox:latest ."
            )

        # Wait for container to be running (offload reload calls to thread)
        for _ in range(30):
            await self._run_in_thread(container.reload)
            if container.status == "running":
                break
            await asyncio.sleep(0.5)
        else:
            await self._run_in_thread(container.remove, force=True)
            async with self._lock:
                self._active.pop(task_id, None)
            raise SandboxError(f"Container for task {task_id} did not start in time")

        sandbox_info = {"container": container, "task_id": task_id}

        # Replace placeholder (or pick up an entry someone else created) under lock
        async with self._lock:
            existing = self._active.get(task_id)
            if existing is not None and existing["container"] is not None:
                # Another caller already created this sandbox; discard ours
                await self._run_in_thread(container.stop, timeout=10)
                await self._run_in_thread(container.remove, force=True)
                return existing
            self._active[task_id] = sandbox_info

        logger.info("sandbox_created", task_id=task_id, container_id=container.id[:12])
        return sandbox_info

    async def exec_command(
        self,
        task_id: str,
        cmd: str,
        timeout: int | None = None,
        env: dict[str, str] | None = None,
        workdir: str = "/workspace",
    ) -> dict[str, Any]:
        """Execute a command inside the sandbox container."""
        sandbox = await self.ensure_sandbox(task_id)
        container = sandbox["container"]
        timeout = timeout or SANDBOX_DEFAULTS["command_timeout"]

        start = time.monotonic()
        try:
            exit_code, output_bytes = await self._run_in_thread(
                container.exec_run,
                cmd=["bash", "-c", cmd],
                environment=env or {},
                workdir=workdir,
                user="agent",
            )
            output = output_bytes.decode("utf-8", errors="replace")

            # Truncate long output
            if len(output) > 20_000:
                truncated = len(output) - 20_000
                output = output[:20_000] + f"\n\n... (输出已截断，省略了 {truncated} 字符)"

            duration_ms = int((time.monotonic() - start) * 1000)

            return {
                "success": exit_code == 0,
                "output": output,
                "exit_code": exit_code,
                "duration_ms": duration_ms,
            }

        except Exception as e:
            logger.error("sandbox_exec_failed", task_id=task_id, error=str(e))
            return {
                "success": False,
                "output": f"Sandbox execution error: {e}",
                "exit_code": -1,
                "duration_ms": int((time.monotonic() - start) * 1000),
                "error": str(e),
            }

    async def read_file(self, task_id: str, path: str) -> str:
        """Read a file from the sandbox workspace."""
        sandbox = await self.ensure_sandbox(task_id)
        container = sandbox["container"]

        exit_code, output = await self._run_in_thread(
            container.exec_run,
            cmd=["cat", path],
            user="agent",
            workdir="/workspace",
        )
        content = output.decode("utf-8", errors="replace")
        if len(content) > 20_000:
            content = content[:20_000] + "\n\n... (文件过大，已截断)"
        return content

    async def write_file(self, task_id: str, path: str, content: str) -> bool:
        """Write content to a file in the sandbox workspace."""
        sandbox = await self.ensure_sandbox(task_id)
        container = sandbox["container"]

        # Base64-encode content to safely pass any characters through the shell,
        # and escape single-quotes in the path to prevent command injection.
        encoded = base64.b64encode(content.encode()).decode()
        safe_path = path.replace("'", "'\\''")
        cmd = (
            f"mkdir -p $(dirname '{safe_path}') && "
            f"echo '{encoded}' | base64 -d > '{safe_path}'"
        )
        exit_code, _ = await self._run_in_thread(
            container.exec_run,
            cmd=["bash", "-c", cmd],
            user="agent",
        )
        return exit_code == 0

    async def destroy(self, task_id: str) -> None:
        """Destroy a sandbox container and clean up resources."""
        async with self._lock:
            sandbox = self._active.pop(task_id, None)

        if sandbox is None:
            return

        container = sandbox["container"]
        if container is None:
            return

        try:
            await self._run_in_thread(container.stop, timeout=10)
            await self._run_in_thread(container.remove, force=True)
            logger.info("sandbox_destroyed", task_id=task_id, container_id=container.id[:12])
        except NotFound:
            pass
        except Exception as e:
            logger.error("sandbox_destroy_failed", task_id=task_id, error=str(e))
