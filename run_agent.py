"""End-to-end Agent runner using LocalSandbox — no Docker/Celery required.
Usage: uv run python run_agent.py "你的任务描述"
"""

import sys
import uuid
import asyncio
from src.sandbox.local import LocalSandbox
from src.tools.registry import ToolRegistry
from src.tools.builtin import BUILTIN_TOOLS
from src.agent.orchestrator import AgentOrchestrator


async def run_agent(prompt: str, max_iterations: int = 30):
    task_id = str(uuid.uuid4())[:8]

    sandbox = LocalSandbox()
    registry = ToolRegistry()
    for tool_cls in BUILTIN_TOOLS:
        registry.register(tool_cls())

    orchestrator = AgentOrchestrator(registry, sandbox)

    print(f"[AGENT] Agent 启动 (task: {task_id})")
    print(f"Task: 任务: {prompt}")
    print(f"{'='*60}")

    async for event in orchestrator.run_stream(
        task_id=task_id, prompt=prompt, max_iterations=max_iterations
    ):
        kind = event.get("type")

        if kind == "thinking":
            print(event.get("delta", ""), end="", flush=True)

        elif kind == "tool_call":
            tool = event.get("tool", "unknown")
            inp = event.get("input", {})
            cmd_preview = str(inp.get("cmd", inp))[:80]
            print(f"\n[TOOL] [{tool}] {cmd_preview}")

        elif kind == "tool_result":
            output = event.get("output", "")
            preview = output[:200].replace("\n", " ")
            print(f"[OUT] {preview}...")

        elif kind == "run_completed":
            print(f"\n{'='*60}")
            print(f"[OK] Agent 执行完成")

        elif kind == "error":
            print(f"\n[ERR] 错误: {event.get('message', 'unknown')}")

    # Cleanup
    await sandbox.destroy(task_id)
    print(f"\n[CLEAN] 工作区已清理")


if __name__ == "__main__":
    prompt = sys.argv[1] if len(sys.argv) > 1 else "创建文件 /workspace/hello.txt，内容为'Hello from Cloud Agent Platform'，然后读取确认"
    asyncio.run(run_agent(prompt))
