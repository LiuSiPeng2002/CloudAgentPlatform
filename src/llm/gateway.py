import asyncio
from collections.abc import AsyncIterator
from typing import Any

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI

from src.shared.config import Settings
from src.shared.exceptions import LLMError


class LLMGateway:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._tokens_used = 0
        self._client = AsyncOpenAI(
            api_key=settings.deepseek_api_key.get_secret_value(),
            base_url=settings.deepseek_base_url,
        )

    @property
    def tokens_used(self) -> int:
        return self._tokens_used

    async def chat(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        tools: list[dict] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        max_retries: int = 3,
    ) -> dict:
        model = model or self.settings.deepseek_model

        last_error = None
        for attempt in range(max_retries):
            try:
                kwargs: dict[str, Any] = dict(
                    model=model,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                if tools:
                    kwargs["tools"] = tools

                response = await self._client.chat.completions.create(**kwargs)

                usage = response.usage
                if usage and usage.total_tokens:
                    self._tokens_used += usage.total_tokens

                choice = response.choices[0]
                msg = choice.message

                result: dict[str, Any] = {"content": msg.content}

                if msg.tool_calls:
                    result["tool_calls"] = [
                        {
                            "id": tc.id,
                            "name": tc.function.name,
                            "args": tc.function.arguments,
                        }
                        for tc in msg.tool_calls
                    ]

                return result

            except APIStatusError as e:
                # Retry only on rate limit (429) and server errors (5xx).
                # Non-transient 4xx errors propagate immediately.
                if e.status_code == 429 or e.status_code >= 500:
                    last_error = e
                else:
                    raise LLMError(f"LLM call failed with status {e.status_code}: {e}") from e
            except (APITimeoutError, APIConnectionError) as e:
                last_error = e
            except Exception as e:
                raise LLMError(f"LLM call failed: {e}") from e

            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)

        raise LLMError(f"LLM call failed after {max_retries} attempts: {last_error}") from last_error

    async def stream_chat(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        tools: list[dict] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
    ) -> AsyncIterator[dict]:
        model = model or self.settings.deepseek_model

        kwargs: dict[str, Any] = dict(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True,
        )
        if tools:
            kwargs["tools"] = tools

        stream = await self._client.chat.completions.create(**kwargs)

        async for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta is None:
                continue

            result: dict[str, Any] = {}

            if delta.content:
                result["content"] = delta.content

            if hasattr(delta, "tool_calls") and delta.tool_calls:
                result["tool_calls"] = [
                    {
                        "id": tc.id,
                        "name": tc.function.name if tc.function else None,
                        "args": tc.function.arguments if tc.function else None,
                    }
                    for tc in delta.tool_calls
                ]

            if result:
                yield result

    def reset_tokens(self):
        self._tokens_used = 0
