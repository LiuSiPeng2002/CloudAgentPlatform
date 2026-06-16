"""Context variables for agent dependency injection — avoids serialization issues with checkpointer."""

from contextvars import ContextVar
from typing import Any

tool_registry_ctx: ContextVar[Any] = ContextVar("tool_registry", default=None)
sandbox_ctx: ContextVar[Any] = ContextVar("sandbox", default=None)
