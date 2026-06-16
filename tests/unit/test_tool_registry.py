import pytest
from unittest.mock import AsyncMock, MagicMock
from src.tools.base import BaseTool
from src.tools.result import ToolResult
from src.tools.registry import ToolRegistry


class MockSandbox:
    async def exec_command(self, task_id, cmd, timeout=60, env=None, workdir="/workspace"):
        return {"success": True, "output": "mock output", "exit_code": 0, "duration_ms": 10}


class EchoTool(BaseTool):
    name = "echo"
    description = "Echo back the input"
    parameters = {
        "type": "object",
        "properties": {
            "message": {"type": "string", "description": "Message to echo"}
        },
        "required": ["message"],
    }

    async def execute(self, sandbox, task_id, **kwargs):
        message = kwargs.get("message", "")
        return ToolResult(success=True, output=message)


class FailingTool(BaseTool):
    name = "failing"
    description = "Always fails"
    parameters = {"type": "object", "properties": {}}

    async def execute(self, sandbox, task_id, **kwargs):
        return ToolResult(success=False, output="", error="By design")


class TestToolRegistry:
    @pytest.fixture
    def registry(self):
        return ToolRegistry()

    @pytest.fixture
    def sandbox(self):
        return MockSandbox()

    def test_register_and_get_tool(self, registry):
        tool = EchoTool()
        registry.register(tool)
        assert registry.get("echo") is tool

    def test_get_missing_tool_raises_keyerror(self, registry):
        with pytest.raises(KeyError):
            registry.get("nonexistent")

    def test_list_tools(self, registry):
        registry.register(EchoTool())
        registry.register(FailingTool())
        tools = registry.list_tools()
        assert len(tools) == 2

    async def test_execute_tool(self, registry, sandbox):
        registry.register(EchoTool())
        result = await registry.execute("echo", sandbox, "task-1", message="hello")
        assert result.success is True
        assert result.output == "hello"

    async def test_execute_failing_tool(self, registry, sandbox):
        registry.register(FailingTool())
        result = await registry.execute("failing", sandbox, "task-1")
        assert result.success is False
        assert result.error == "By design"

    async def test_execute_missing_tool_raises_keyerror(self, registry, sandbox):
        with pytest.raises(KeyError, match="Tool 'nonexistent' not found"):
            await registry.execute("nonexistent", sandbox, "task-1")

    def test_as_openai_tools(self, registry):
        registry.register(EchoTool())
        tools = registry.as_openai_tools()
        assert len(tools) == 1
        assert tools[0]["type"] == "function"
        assert tools[0]["function"]["name"] == "echo"

    def test_truncate_long_output(self):
        long_output = "x" * 30_000
        result = ToolResult(success=True, output=long_output)
        assert len(result.output) <= 20_000
        assert "输出已截断" in result.output

    def test_short_output_not_truncated(self):
        result = ToolResult(success=True, output="short")
        assert result.output == "short"

    def test_truncate_boundary_exact(self):
        output = "x" * 20_000
        result = ToolResult(success=True, output=output)
        assert len(result.output) == 20_000
        assert "输出已截断" not in result.output
