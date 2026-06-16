import pytest
from unittest.mock import AsyncMock, patch, MagicMock

import httpx
from openai import APITimeoutError, APIStatusError

from src.llm.gateway import LLMGateway
from src.shared.config import Settings
from src.shared.exceptions import LLMError


def _make_settings():
    return Settings(
        deepseek_api_key="test-key",
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-v4-pro",
    )


@pytest.fixture
def gateway():
    return LLMGateway(_make_settings())


class TestLLMGateway:
    async def test_chat_returns_content(self, gateway):
        mock_msg = MagicMock(content="Hello", tool_calls=None)
        mock_choice = MagicMock(message=mock_msg)
        mock_response = MagicMock(choices=[mock_choice], usage=MagicMock(total_tokens=10))

        with patch.object(gateway._client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            result = await gateway.chat(
                messages=[{"role": "user", "content": "hi"}],
            )

        assert result["content"] == "Hello"
        assert gateway.tokens_used == 10

    async def test_chat_with_tools(self, gateway):
        mock_func = MagicMock()
        mock_func.name = "bash"
        mock_func.arguments = '{"cmd": "ls"}'
        mock_tc = MagicMock(id="call_1", function=mock_func)
        mock_msg = MagicMock(content=None, tool_calls=[mock_tc])
        mock_choice = MagicMock(message=mock_msg)
        mock_response = MagicMock(choices=[mock_choice], usage=MagicMock(total_tokens=50))

        tools = [{"type": "function", "function": {"name": "bash", "description": "Run command", "parameters": {}}}]

        with patch.object(gateway._client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            result = await gateway.chat(
                messages=[{"role": "user", "content": "list files"}],
                tools=tools,
            )

        assert result["tool_calls"][0]["name"] == "bash"
        assert result["tool_calls"][0]["args"] == '{"cmd": "ls"}'

    async def test_retry_on_error(self, gateway):
        req = httpx.Request("POST", "https://api.deepseek.com/v1/chat/completions")
        fail_twice = [
            APITimeoutError(request=req),
            APITimeoutError(request=req),
            MagicMock(choices=[MagicMock(message=MagicMock(content="ok", tool_calls=None))], usage=MagicMock(total_tokens=5)),
        ]
        with patch.object(gateway._client.chat.completions, "create", new=AsyncMock(side_effect=fail_twice)):
            result = await gateway.chat(
                messages=[{"role": "user", "content": "hi"}],
            )
        assert result["content"] == "ok"

    async def test_max_retries_exceeded(self, gateway):
        req = httpx.Request("POST", "https://api.deepseek.com/v1/chat/completions")
        with patch.object(gateway._client.chat.completions, "create", new=AsyncMock(side_effect=APITimeoutError(request=req))):
            with pytest.raises(LLMError):
                await gateway.chat(
                    messages=[{"role": "user", "content": "hi"}],
                    max_retries=1,
                )

    async def test_non_transient_4xx_no_retry(self, gateway):
        req = httpx.Request("POST", "https://api.deepseek.com/v1/chat/completions")
        resp = httpx.Response(400, request=req)
        with patch.object(gateway._client.chat.completions, "create", new=AsyncMock(side_effect=APIStatusError("Bad Request", response=resp, body=None))):
            with pytest.raises(LLMError) as exc_info:
                await gateway.chat(
                    messages=[{"role": "user", "content": "hi"}],
                    max_retries=3,
                )
        assert "status 400" in str(exc_info.value)

    async def test_stream_chat_yields_chunks(self, gateway):
        class MockStream:
            def __init__(self):
                self._chunks = [
                    MagicMock(choices=[MagicMock(delta=MagicMock(content="Hello", tool_calls=None))]),
                    MagicMock(choices=[MagicMock(delta=MagicMock(content=" world", tool_calls=None))]),
                ]
                self._idx = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                if self._idx >= len(self._chunks):
                    raise StopAsyncIteration
                chunk = self._chunks[self._idx]
                self._idx += 1
                return chunk

        with patch.object(gateway._client.chat.completions, "create", new=AsyncMock(return_value=MockStream())):
            chunks = []
            async for chunk in gateway.stream_chat(
                messages=[{"role": "user", "content": "hi"}],
            ):
                chunks.append(chunk)

        assert len(chunks) == 2
        assert chunks[0]["content"] == "Hello"
        assert chunks[1]["content"] == " world"
