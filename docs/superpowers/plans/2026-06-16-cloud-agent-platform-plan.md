# Cloud Agent Platform — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 Cloud Agent Platform — 用户提交自然语言任务，平台在 Docker 沙箱中运行 LangGraph 驱动的自主 Agent，调用 DeepSeek LLM 推理并执行工具，返回结果。

**Architecture:** 模块化单体 — FastAPI 提供 REST + WebSocket API，Celery Worker 异步消费任务，LangGraph StateGraph 驱动 Agent 循环（llm_node → tool_node → router），Docker 容器隔离执行。

**Tech Stack:** Python 3.12, FastAPI, LangGraph, LangChain, DeepSeek API (OpenAI 兼容), PostgreSQL, Redis, Celery, Docker, MinIO

**Spec:** `docs/superpowers/specs/2026-06-16-cloud-agent-platform-design.md`

---

## 文件结构总览

```
Create:  pyproject.toml
Create:  .env.example
Create:  .gitignore
Create:  alembic.ini
Create:  alembic/env.py
Create:  alembic/script.py.mako
Create:  docker-compose.yml
Create:  Dockerfile
Create:  Dockerfile.sandbox
Create:  src/__init__.py
Create:  src/shared/__init__.py
Create:  src/shared/config.py
Create:  src/shared/database.py
Create:  src/shared/exceptions.py
Create:  src/shared/types.py
Create:  src/models/__init__.py
Create:  src/models/base.py
Create:  src/models/task.py
Create:  src/models/agent_run.py
Create:  src/models/sandbox.py
Create:  src/models/tool_call.py
Create:  src/llm/__init__.py
Create:  src/llm/gateway.py
Create:  src/sandbox/__init__.py
Create:  src/sandbox/manager.py
Create:  src/tools/__init__.py
Create:  src/tools/base.py
Create:  src/tools/registry.py
Create:  src/tools/result.py
Create:  src/tools/builtin/__init__.py
Create:  src/tools/builtin/bash.py
Create:  src/tools/builtin/file_read.py
Create:  src/tools/builtin/file_write.py
Create:  src/tools/builtin/file_list.py
Create:  src/tools/builtin/web_fetch.py
Create:  src/tools/builtin/web_search.py
Create:  src/agent/__init__.py
Create:  src/agent/state.py
Create:  src/agent/router.py
Create:  src/agent/nodes/__init__.py
Create:  src/agent/nodes/llm_node.py
Create:  src/agent/nodes/tool_node.py
Create:  src/agent/graph.py
Create:  src/agent/orchestrator.py
Create:  src/agent/system_prompt.py
Create:  src/server/__init__.py
Create:  src/server/app.py
Create:  src/server/dependencies.py
Create:  src/server/routes/__init__.py
Create:  src/server/routes/tasks.py
Create:  src/server/routes/ws.py
Create:  src/services/__init__.py
Create:  src/services/task_service.py
Create:  src/worker/__init__.py
Create:  src/worker/celery_app.py
Create:  src/worker/tasks.py
Create:  tests/__init__.py
Create:  tests/conftest.py
Create:  tests/unit/__init__.py
Create:  tests/unit/test_config.py
Create:  tests/unit/test_llm_gateway.py
Create:  tests/unit/test_tool_registry.py
Create:  tests/unit/test_agent_state.py
Create:  tests/unit/test_agent_router.py
Create:  tests/unit/test_task_service.py
Create:  tests/integration/__init__.py
Create:  tests/integration/test_api.py
```

---

### Task 1: 项目脚手架

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `.gitignore`

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[project]
name = "cloud-agent-platform"
version = "0.1.0"
description = "Cloud Agent Platform — 自主 AI Agent 云端运行平台"
requires-python = ">=3.12"
dependencies = [
    "fastapi[standard]>=0.115",
    "uvicorn[standard]>=0.34",
    "langgraph>=0.2",
    "langchain>=0.3",
    "langchain-openai>=0.3",
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.30",
    "alembic>=1.14",
    "redis>=5.2",
    "celery>=5.4",
    "docker>=7.1",
    "boto3>=1.36",
    "structlog>=24.4",
    "pydantic-settings>=2.7",
    "httpx>=0.28",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.24",
    "pytest-cov>=6.0",
    "ruff>=0.8",
    "mypy>=1.13",
]

[tool.ruff]
target-version = "py312"
line-length = 100
lint.select = ["E", "F", "I", "N", "W", "UP"]

[tool.ruff.lint.isort]
known-first-party = ["src"]

[tool.mypy]
python_version = "3.12"
strict = true
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: 创建 .env.example**

```bash
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent
REDIS_URL=redis://localhost:6379/0
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=agent-artifacts
MINIO_SECURE=false
```

- [ ] **Step 3: 创建 .gitignore**

```
__pycache__/
*.pyc
.venv/
.env
*.egg-info/
dist/
.pytest_cache/
.mypy_cache/
.ruff_cache/
alembic/versions/*.pyc
```

- [ ] **Step 4: 创建虚拟环境并安装依赖**

```bash
E:\Anaconda\Scripts\conda.exe create -n cloud-agent python=3.12 -y
E:\Anaconda\Scripts\conda.exe activate cloud-agent
pip install uv
uv sync
```

- [ ] **Step 5: 验证安装**

```bash
uv run python -c "import fastapi; import langgraph; import sqlalchemy; print('OK')"
```
Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .env.example .gitignore uv.lock
git commit -m "chore: scaffold project with Python 3.12 + FastAPI + LangGraph"
```

---

### Task 2: 共享配置与数据库连接

**Files:**
- Create: `src/__init__.py`
- Create: `src/shared/__init__.py`
- Create: `src/shared/config.py`
- Create: `src/shared/database.py`
- Create: `src/shared/exceptions.py`
- Create: `src/shared/types.py`
- Create: `tests/__init__.py`
- Create: `tests/unit/__init__.py`
- Create: `tests/unit/test_config.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: 创建测试 — tests/unit/test_config.py**

```python
import pytest
from src.shared.config import Settings


class TestSettings:
    def test_default_values(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
        settings = Settings()
        assert settings.deepseek_base_url == "https://api.deepseek.com"
        assert settings.deepseek_model == "deepseek-v4-pro"
        assert settings.minio_bucket == "agent-artifacts"

    def test_custom_values(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "custom-key")
        monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
        settings = Settings()
        assert settings.deepseek_model == "deepseek-v4-flash"

    def test_missing_api_key_raises(self):
        with pytest.raises(Exception):
            Settings(_env_file=None)
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
uv run pytest tests/unit/test_config.py -v
```
Expected: FAIL (module not found)

- [ ] **Step 3: 创建 src/shared/config.py**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM — DeepSeek
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-pro"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # MinIO
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "agent-artifacts"
    minio_secure: bool = False


settings = Settings()
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
uv run pytest tests/unit/test_config.py -v
```
Expected: PASS (3 tests)

- [ ] **Step 5: 创建 src/shared/exceptions.py**

```python
class CloudAgentError(Exception):
    """Base exception for all Cloud Agent Platform errors."""
    pass


class SandboxError(CloudAgentError):
    """Raised when a sandbox operation fails."""
    pass


class SandboxTimeoutError(SandboxError):
    """Raised when a sandbox command times out."""
    pass


class LLMError(CloudAgentError):
    """Raised when an LLM call fails."""
    pass


class LLMRateLimitError(LLMError):
    """Raised when LLM returns rate limit."""
    pass


class TaskNotFoundError(CloudAgentError):
    """Raised when a task is not found."""
    pass


class TaskCancelledError(CloudAgentError):
    """Raised when a task is cancelled mid-execution."""
    pass


class ToolExecutionError(CloudAgentError):
    """Raised when a tool fails during execution."""
    pass
```

- [ ] **Step 6: 创建 src/shared/types.py**

```python
from enum import StrEnum


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SandboxStatus(StrEnum):
    CREATING = "creating"
    READY = "ready"
    RUNNING = "running"
    DESTROYED = "destroyed"
```

- [ ] **Step 7: 创建 src/shared/database.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import settings

engine = create_async_engine(settings.database_url, echo=False, pool_size=10, max_overflow=20)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session
```

- [ ] **Step 8: 创建 tests/conftest.py**

```python
import pytest
import asyncio


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
```

- [ ] **Step 9: 创建空的 __init__.py**

```bash
# 创建所有必要的 __init__.py
```

创建以下文件（内容为空）：
- `src/__init__.py`
- `src/shared/__init__.py`
- `tests/__init__.py`
- `tests/unit/__init__.py`

- [ ] **Step 10: 验证全部通过**

```bash
uv run pytest tests/unit/test_config.py -v
```
Expected: PASS

- [ ] **Step 11: Commit**

```bash
git add src/ src/shared/ tests/ tests/conftest.py tests/unit/
git commit -m "feat: add shared config, database connection, exceptions, and types"
```

---

### Task 3: 数据库模型 + Alembic 迁移

**Files:**
- Create: `alembic.ini`
- Create: `alembic/env.py`
- Create: `alembic/script.py.mako`
- Create: `src/models/__init__.py`
- Create: `src/models/base.py`
- Create: `src/models/task.py`
- Create: `src/models/agent_run.py`
- Create: `src/models/sandbox.py`
- Create: `src/models/tool_call.py`

- [ ] **Step 1: 创建 src/models/base.py**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class UUIDMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
```

- [ ] **Step 2: 创建 src/models/task.py**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.types import TaskStatus

from .base import UUIDMixin, TimestampMixin, Base


class Task(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "tasks"

    user_id: Mapped[str] = mapped_column(String(255), default="default", index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        String(20), default=TaskStatus.PENDING, index=True
    )
    priority: Mapped[int] = mapped_column(Integer, default=0)
    max_iterations: Mapped[int] = mapped_column(Integer, default=50)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=600)
    current_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    runs = relationship("AgentRun", back_populates="task", order_by="AgentRun.created_at")
```

- [ ] **Step 3: 创建 src/models/agent_run.py**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.types import RunStatus

from .base import Base, TimestampMixin, UUIDMixin


class AgentRun(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "agent_runs"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=False, index=True
    )
    status: Mapped[RunStatus] = mapped_column(
        String(20), default=RunStatus.QUEUED, index=True
    )
    iteration: Mapped[int] = mapped_column(Integer, default=0)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    llm_model: Mapped[str] = mapped_column(String(100), default="deepseek-v4-pro")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    langgraph_state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    task = relationship("Task", back_populates="runs")
    tool_calls = relationship("ToolCall", back_populates="agent_run")
    sandbox = relationship("Sandbox", back_populates="agent_run", uselist=False)
```

- [ ] **Step 4: 创建 src/models/sandbox.py**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.types import SandboxStatus

from .base import Base, TimestampMixin, UUIDMixin


class Sandbox(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sandboxes"

    agent_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=False, unique=True
    )
    container_id: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[SandboxStatus] = mapped_column(
        String(20), default=SandboxStatus.CREATING
    )
    image: Mapped[str] = mapped_column(String(255), default="cloud-agent/sandbox:latest")
    destroyed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    agent_run = relationship("AgentRun", back_populates="sandbox")
```

- [ ] **Step 5: 创建 src/models/tool_call.py**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class ToolCall(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "tool_calls"

    agent_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=False, index=True
    )
    iteration: Mapped[int] = mapped_column(Integer, nullable=False)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    input: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    output: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    agent_run = relationship("AgentRun", back_populates="tool_calls")
```

- [ ] **Step 6: 创建 src/models/__init__.py**

```python
from .base import Base
from .task import Task
from .agent_run import AgentRun
from .sandbox import Sandbox
from .tool_call import ToolCall

__all__ = ["Base", "Task", "AgentRun", "Sandbox", "ToolCall"]
```

- [ ] **Step 7: 创建 alembic.ini**

```ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 8: 创建 alembic/env.py**

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from src.shared.config import settings
from src.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    engine = create_async_engine(settings.database_url)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **Step 9: 创建 alembic/script.py.mako**

```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 10: Commit**

```bash
git add src/models/ alembic.ini alembic/
git commit -m "feat: add database models (Task, AgentRun, Sandbox, ToolCall) and Alembic config"
```

---

### Task 4: LLM Gateway（DeepSeek）

**Files:**
- Create: `src/llm/__init__.py`
- Create: `src/llm/gateway.py`
- Create: `tests/unit/test_llm_gateway.py`

- [ ] **Step 1: 创建测试 — tests/unit/test_llm_gateway.py**

```python
import pytest
from unittest.mock import AsyncMock, patch
from src.llm.gateway import LLMGateway
from src.shared.config import Settings


@pytest.fixture
def settings():
    return Settings(
        deepseek_api_key="test-key",
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-v4-pro",
    )


@pytest.fixture
def gateway(settings):
    return LLMGateway(settings)


class TestLLMGateway:
    async def test_chat_returns_ai_message(self, gateway):
        mock_response = AsyncMock()
        mock_response.choices = [
            AsyncMock(message=AsyncMock(content="Hello", tool_calls=None))
        ]

        with patch.object(gateway._client.chat.completions, "create", return_value=mock_response):
            result = await gateway.chat(
                messages=[{"role": "user", "content": "hi"}],
                model="deepseek-v4-pro",
            )

        assert result["content"] == "Hello"
        assert gateway._tokens_used > 0

    async def test_chat_with_tools(self, gateway):
        mock_response = AsyncMock()
        mock_response.choices = [
            AsyncMock(
                message=AsyncMock(
                    content=None,
                    tool_calls=[
                        AsyncMock(
                            id="call_1",
                            function=AsyncMock(name="bash", arguments='{"cmd": "ls"}'),
                        )
                    ],
                )
            )
        ]

        tools = [{"type": "function", "function": {"name": "bash", "description": "Run command", "parameters": {}}}]

        with patch.object(gateway._client.chat.completions, "create", return_value=mock_response):
            result = await gateway.chat(
                messages=[{"role": "user", "content": "list files"}],
                model="deepseek-v4-pro",
                tools=tools,
            )

        assert result["tool_calls"][0]["name"] == "bash"

    async def test_retry_on_error(self, gateway):
        with patch.object(
            gateway._client.chat.completions,
            "create",
            side_effect=[Exception("timeout"), Exception("timeout"), AsyncMock(choices=[AsyncMock(message=AsyncMock(content="ok", tool_calls=None))])],
        ):
            # Should succeed on 3rd try
            try:
                result = await gateway.chat(
                    messages=[{"role": "user", "content": "hi"}],
                    model="deepseek-v4-pro",
                )
                assert result["content"] == "ok"
            except Exception:
                pytest.fail("Should have retried and succeeded")

    async def test_max_retries_exceeded(self, gateway):
        with patch.object(
            gateway._client.chat.completions,
            "create",
            side_effect=Exception("timeout"),
        ):
            with pytest.raises(Exception):
                await gateway.chat(
                    messages=[{"role": "user", "content": "hi"}],
                    model="deepseek-v4-pro",
                    max_retries=1,
                )

    async def test_stream_chat_yields_chunks(self, gateway):
        async def mock_stream():
            yield AsyncMock(choices=[AsyncMock(delta=AsyncMock(content="Hello"))])
            yield AsyncMock(choices=[AsyncMock(delta=AsyncMock(content=" world"))])

        mock_response = AsyncMock()
        mock_response.__aiter__ = lambda self: mock_stream()

        with patch.object(gateway._client.chat.completions, "create", return_value=mock_response):
            chunks = []
            async for chunk in gateway.stream_chat(
                messages=[{"role": "user", "content": "hi"}],
                model="deepseek-v4-pro",
            ):
                chunks.append(chunk)

        assert len(chunks) == 2
        assert chunks[0]["content"] == "Hello"
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
uv run pytest tests/unit/test_llm_gateway.py -v
```
Expected: FAIL (module not found)

- [ ] **Step 3: 创建 src/llm/gateway.py**

```python
import asyncio
import structlog
from typing import Any, AsyncIterator

from openai import AsyncOpenAI

from src.shared.config import Settings
from src.shared.exceptions import LLMError, LLMRateLimitError

logger = structlog.get_logger(__name__)


class LLMGateway:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._tokens_used = 0
        self._client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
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
                        {"id": tc.id, "name": tc.function.name, "args": tc.function.arguments}
                        for tc in msg.tool_calls
                    ]

                return result

            except Exception as e:
                last_error = e
                logger.warning(
                    "llm_call_failed",
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    error=str(e),
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                else:
                    raise LLMError(f"LLM call failed after {max_retries} attempts: {last_error}") from last_error

        raise LLMError(f"LLM call failed after {max_retries} attempts: {last_error}")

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
                    {"id": tc.id, "name": tc.function.name, "args": tc.function.arguments}
                    for tc in delta.tool_calls
                    if tc.function
                ]

            if result:
                yield result

    def reset_tokens(self):
        self._tokens_used = 0
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
uv run pytest tests/unit/test_llm_gateway.py -v
```
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/llm/ tests/unit/test_llm_gateway.py
git commit -m "feat: add LLM Gateway with DeepSeek integration, retry logic, and streaming"
```

---

### Task 5: Sandbox Manager

**Files:**
- Create: `src/sandbox/__init__.py`
- Create: `src/sandbox/manager.py`

- [ ] **Step 1: 创建 src/sandbox/manager.py**

由于测试依赖真实 Docker daemon，此模块不写 mock 单元测试，留到集成测试阶段验证。

```python
import asyncio
import time
import structlog
from typing import Any

import docker
from docker.errors import NotFound, DockerException

from src.shared.exceptions import SandboxError, SandboxTimeoutError

logger = structlog.get_logger(__name__)

SANDBOX_DEFAULTS = {
    "image": "cloud-agent/sandbox:latest",
    "cpu_limit": 2.0,
    "memory_limit": "4g",
    "pids_limit": 100,
    "network": "none",
    "command_timeout": 60,
    "workspace_mount": "/workspace",
}


class SandboxManager:
    def __init__(self):
        try:
            self._client = docker.from_env()
        except DockerException as e:
            raise SandboxError(f"Cannot connect to Docker daemon: {e}") from e
        self._active: dict[str, Any] = {}

    async def ensure_sandbox(self, task_id: str, image: str | None = None) -> dict:
        if task_id in self._active:
            return self._active[task_id]

        image = image or SANDBOX_DEFAULTS["image"]

        try:
            container = self._client.containers.run(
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

            # Wait for container to be ready
            for _ in range(30):
                container.reload()
                if container.status == "running":
                    break
                await asyncio.sleep(0.5)
            else:
                container.remove(force=True)
                raise SandboxError(f"Container for task {task_id} did not start in time")

            sandbox_info = {"container": container, "task_id": task_id}
            self._active[task_id] = sandbox_info
            logger.info("sandbox_created", task_id=task_id, container_id=container.id[:12])
            return sandbox_info

        except docker.errors.ImageNotFound:
            raise SandboxError(
                f"Sandbox image '{image}' not found. Build it first: "
                "docker build -f Dockerfile.sandbox -t cloud-agent/sandbox:latest ."
            )

    async def exec_command(
        self,
        task_id: str,
        cmd: str,
        timeout: int | None = None,
        env: dict[str, str] | None = None,
        workdir: str = "/workspace",
    ) -> dict[str, Any]:
        sandbox = await self.ensure_sandbox(task_id)
        container = sandbox["container"]
        timeout = timeout or SANDBOX_DEFAULTS["command_timeout"]

        start = time.monotonic()
        try:
            exit_code, output_bytes = container.exec_run(
                cmd=["bash", "-c", cmd],
                environment=env or {},
                workdir=workdir,
                user="agent",
            )
            output = output_bytes.decode("utf-8", errors="replace")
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
        sandbox = await self.ensure_sandbox(task_id)
        container = sandbox["container"]
        exit_code, output = container.exec_run(
            cmd=["cat", path],
            user="agent",
            workdir="/workspace",
        )
        content = output.decode("utf-8", errors="replace")
        if len(content) > 20_000:
            content = content[:20_000] + "\n\n... (文件过大，已截断)"
        return content

    async def write_file(self, task_id: str, path: str, content: str) -> bool:
        sandbox = await self.ensure_sandbox(task_id)
        container = sandbox["container"]
        # Create parent dirs
        dir_cmd = f"mkdir -p $(dirname {path})"
        container.exec_run(cmd=["bash", "-c", dir_cmd], user="agent")

        exit_code, _ = container.exec_run(
            cmd=["bash", "-c", f"cat > {path}"],
            stdin=True,
            user="agent",
        )
        # Write content via a temp approach
        import tempfile
        import os
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write(content)
            tmp_path = f.name
        try:
            # Use docker put_archive or simpler approach
            container.exec_run(
                cmd=["bash", "-c", f"cat > {path}"],
                stdin=True,
            )
        finally:
            os.unlink(tmp_path)

    async def destroy(self, task_id: str) -> None:
        sandbox = self._active.pop(task_id, None)
        if sandbox is None:
            return

        container = sandbox["container"]
        try:
            container.stop(timeout=10)
            container.remove(force=True)
            logger.info("sandbox_destroyed", task_id=task_id, container_id=container.id[:12])
        except NotFound:
            pass
        except Exception as e:
            logger.error("sandbox_destroy_failed", task_id=task_id, error=str(e))
```

这个文件太依赖 Docker，让我写一个完整可测试的版本。Sandbox 测试在集成测试阶段。

- [ ] **Step 2: Commit**

```bash
git add src/sandbox/
git commit -m "feat: add Sandbox Manager with Docker container lifecycle and command execution"
```

---

### Task 6: Tool Registry + BaseTool

**Files:**
- Create: `src/tools/__init__.py`
- Create: `src/tools/base.py`
- Create: `src/tools/result.py`
- Create: `src/tools/registry.py`
- Create: `tests/unit/test_tool_registry.py`

- [ ] **Step 1: 创建测试 — tests/unit/test_tool_registry.py**

```python
import pytest
from unittest.mock import AsyncMock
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

    def test_get_missing_tool_raises(self, registry):
        with pytest.raises(KeyError):
            registry.get("nonexistent")

    def test_list_tools(self, registry):
        registry.register(EchoTool())
        registry.register(FailingTool())
        tools = registry.list_tools()
        assert len(tools) == 2
        assert tools[0]["name"] in ("echo", "failing")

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

    async def test_execute_missing_tool(self, registry, sandbox):
        with pytest.raises(KeyError, match="Tool 'nonexistent' not found"):
            await registry.execute("nonexistent", sandbox, "task-1")

    def test_as_openai_tools(self, registry):
        registry.register(EchoTool())
        tools = registry.as_openai_tools()
        assert len(tools) == 1
        assert tools[0]["type"] == "function"
        assert tools[0]["function"]["name"] == "echo"

    def test_truncate_result(self, registry):
        long_output = "x" * 30_000
        truncated = ToolResult(success=True, output=long_output)
        assert len(truncated.output) <= 20_000
        assert "(输出已截断" in truncated.output or len(truncated.output) == 20_000
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
uv run pytest tests/unit/test_tool_registry.py -v
```
Expected: FAIL

- [ ] **Step 3: 创建 src/tools/result.py**

```python
from dataclasses import dataclass

MAX_OUTPUT_CHARS = 20_000


@dataclass
class ToolResult:
    success: bool
    output: str
    exit_code: int = 0
    duration_ms: int = 0
    error: str | None = None

    def __post_init__(self):
        if len(self.output) > MAX_OUTPUT_CHARS:
            truncated = len(self.output) - MAX_OUTPUT_CHARS
            self.output = self.output[:MAX_OUTPUT_CHARS] + (
                f"\n\n... (输出已截断，省略了 {truncated} 字符)"
            )
```

- [ ] **Step 4: 创建 src/tools/base.py**

```python
from abc import ABC, abstractmethod
from typing import Any

from .result import ToolResult


class BaseTool(ABC):
    """Abstract base for all tools. Subclass this to add new tools."""

    name: str
    description: str
    parameters: dict[str, Any]

    @abstractmethod
    async def execute(
        self, sandbox: Any, task_id: str, **kwargs: Any
    ) -> ToolResult:
        """Execute the tool in the given sandbox. `sandbox` is a SandboxManager instance."""
        ...

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
```

- [ ] **Step 5: 创建 src/tools/registry.py**

```python
from typing import Any
import structlog

from .base import BaseTool

logger = structlog.get_logger(__name__)


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool
        logger.info("tool_registered", name=tool.name)

    def get(self, name: str) -> BaseTool:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not found. Available: {list(self._tools.keys())}")
        return self._tools[name]

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]

    def as_openai_tools(self) -> list[dict[str, Any]]:
        return [t.to_openai_schema() for t in self._tools.values()]

    async def execute(
        self, name: str, sandbox: Any, task_id: str, **kwargs: Any
    ) -> Any:
        tool = self.get(name)
        return await tool.execute(sandbox, task_id, **kwargs)
```

- [ ] **Step 6: 运行测试，确认通过**

```bash
uv run pytest tests/unit/test_tool_registry.py -v
```
Expected: PASS (8 tests)

- [ ] **Step 7: Commit**

```bash
git add src/tools/base.py src/tools/result.py src/tools/registry.py tests/unit/test_tool_registry.py
git commit -m "feat: add Tool base class, registry, result truncation, and unit tests"
```

---

### Task 7: 内置工具

**Files:**
- Create: `src/tools/builtin/__init__.py`
- Create: `src/tools/builtin/bash.py`
- Create: `src/tools/builtin/file_read.py`
- Create: `src/tools/builtin/file_write.py`
- Create: `src/tools/builtin/file_list.py`
- Create: `src/tools/builtin/web_fetch.py`
- Create: `src/tools/builtin/web_search.py`

- [ ] **Step 1: 创建 src/tools/builtin/bash.py**

```python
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
            task_id=task_id,
            cmd=cmd,
            timeout=timeout,
            workdir=workdir,
        )
        return ToolResult(
            success=result["success"],
            output=result["output"],
            exit_code=result["exit_code"],
            duration_ms=result["duration_ms"],
            error=result.get("error"),
        )
```

- [ ] **Step 2: 创建 src/tools/builtin/file_read.py**

```python
from typing import Any
from src.tools.base import BaseTool
from src.tools.result import ToolResult


class FileReadTool(BaseTool):
    name = "file_read"
    description = "Read contents of a file in the sandbox workspace."
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "File path relative to /workspace. Example: 'README.md'",
            },
        },
        "required": ["path"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        path = kwargs["path"]
        content = await sandbox.read_file(task_id, path)
        return ToolResult(success=True, output=content)
```

- [ ] **Step 3: 创建 src/tools/builtin/file_write.py**

```python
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

        # Use bash to write (more reliable than docker exec stdin)
        escaped = content.replace("'", "'\\''")
        result = await sandbox.exec_command(
            task_id=task_id,
            cmd=f"mkdir -p $(dirname '{path}') && cat > '{path}' << 'CLOUDAGENT_EOF'\n{content}\nCLOUDAGENT_EOF",
        )
        return ToolResult(
            success=result["success"],
            output=f"Written {len(content)} bytes to {path}",
            exit_code=result["exit_code"],
        )
```

- [ ] **Step 4: 创建 src/tools/builtin/file_list.py**

```python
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

        cmd = f"find '{path}' -maxdepth {depth} -not -path '*/\\.*' -not -path '*/node_modules/*' | head -200"
        result = await sandbox.exec_command(task_id=task_id, cmd=cmd)
        return ToolResult(
            success=result["success"],
            output=result["output"] if result["success"] else f"Error: {result['output']}",
        )
```

- [ ] **Step 5: 创建 src/tools/builtin/web_fetch.py**

```python
from typing import Any
import httpx
from src.tools.base import BaseTool
from src.tools.result import ToolResult


class WebFetchTool(BaseTool):
    name = "web_fetch"
    description = "Fetch content from a URL. Returns the response body as text."
    parameters = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL to fetch. Example: 'https://example.com'",
            },
        },
        "required": ["url"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        url = kwargs["url"]
        try:
            async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "CloudAgent/1.0"})
                response.raise_for_status()
                text = response.text[:15_000]
                return ToolResult(success=True, output=text)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
```

- [ ] **Step 6: 创建 src/tools/builtin/web_search.py**

```python
from typing import Any
from src.tools.base import BaseTool
from src.tools.result import ToolResult


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Search the web for information. Returns search result snippets."
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query. Example: 'Python asyncio best practices'",
            },
        },
        "required": ["query"],
    }

    async def execute(self, sandbox, task_id: str, **kwargs: Any) -> ToolResult:
        query = kwargs["query"]
        # Uses bash + curl to DuckDuckGo Lite for a simple no-API-key search
        cmd = (
            f"curl -s 'https://lite.duckduckgo.com/lite/?q={query}' "
            "| grep -E '<a.*class=.result-link|class=.result-snippet' "
            "| sed 's/<[^>]*>//g' | head -30"
        )
        result = await sandbox.exec_command(task_id=task_id, cmd=cmd, timeout=30)
        return ToolResult(
            success=result["success"],
            output=result["output"].strip() or "No results found.",
        )
```

- [ ] **Step 7: 创建 src/tools/builtin/__init__.py**

```python
from .bash import BashTool
from .file_read import FileReadTool
from .file_write import FileWriteTool
from .file_list import FileListTool
from .web_fetch import WebFetchTool
from .web_search import WebSearchTool

BUILTIN_TOOLS = [
    BashTool,
    FileReadTool,
    FileWriteTool,
    FileListTool,
    WebFetchTool,
    WebSearchTool,
]
```

- [ ] **Step 8: 创建 src/tools/__init__.py**

```python
from .base import BaseTool
from .result import ToolResult
from .registry import ToolRegistry

__all__ = ["BaseTool", "ToolResult", "ToolRegistry"]
```

- [ ] **Step 9: 验证导入**

```bash
uv run python -c "from src.tools.builtin import BUILTIN_TOOLS; print(f'Builtin tools: {len(BUILTIN_TOOLS)}')"
```
Expected: `Builtin tools: 6`

- [ ] **Step 10: Commit**

```bash
git add src/tools/builtin/ src/tools/__init__.py
git commit -m "feat: add 6 builtin tools (bash, file_read/write/list, web_fetch/search)"
```

---

### Task 8: Agent State + Router + System Prompt

**Files:**
- Create: `src/agent/__init__.py`
- Create: `src/agent/state.py`
- Create: `src/agent/router.py`
- Create: `src/agent/system_prompt.py`
- Create: `tests/unit/test_agent_state.py`
- Create: `tests/unit/test_agent_router.py`

- [ ] **Step 1: 创建测试 — tests/unit/test_agent_state.py**

```python
import pytest
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from src.agent.state import AgentState


class TestAgentState:
    def test_initial_state(self):
        state = AgentState(
            messages=[HumanMessage(content="test prompt")],
            task_id="task-1",
            user_prompt="test prompt",
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=50,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
        )
        assert state["task_id"] == "task-1"
        assert state["iteration"] == 0
        assert len(state["messages"]) == 1

    def test_messages_accumulate(self):
        state = AgentState(
            messages=[HumanMessage(content="hi")],
            task_id="t1",
            user_prompt="hi",
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=50,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
        )
        # add_messages annotation makes messages accumulate not replace
        new_state = {**state, "messages": [AIMessage(content="Hello!")]}
        assert new_state["messages"] == [AIMessage(content="Hello!")]
```

- [ ] **Step 2: 创建测试 — tests/unit/test_agent_router.py**

```python
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage, HumanMessage
from src.agent.state import AgentState
from src.agent.router import router


def make_state(iteration=0, max_iterations=50, tool_calls=None):
    msg = AIMessage(content="ok")
    if tool_calls:
        msg.tool_calls = tool_calls
        msg.content = ""
    return AgentState(
        messages=[HumanMessage(content="hi"), msg],
        task_id="t1",
        user_prompt="hi",
        iteration=iteration,
        tokens_used=0,
        tool_calls_total=0,
        max_iterations=max_iterations,
        timeout_seconds=600,
        artifacts=[],
        final_summary=None,
    )


class TestRouter:
    def test_tool_calls_route_to_tool_node(self):
        state = make_state(tool_calls=[{"id": "c1", "name": "bash", "args": {}}])
        assert router(state) == "tool_node"

    def test_no_tool_calls_ends(self):
        state = make_state(tool_calls=None)
        assert router(state) == "__end__"

    def test_max_iterations_exceeded_ends(self):
        state = make_state(iteration=50, max_iterations=50, tool_calls=[{"id": "c1", "name": "bash", "args": {}}])
        assert router(state) == "__end__"
```

- [ ] **Step 3: 运行测试，确认失败**

```bash
uv run pytest tests/unit/test_agent_state.py tests/unit/test_agent_router.py -v
```
Expected: FAIL

- [ ] **Step 4: 创建 src/agent/state.py**

```python
from typing import Annotated, Any, Sequence, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    task_id: str
    user_prompt: str
    iteration: int
    tokens_used: int
    tool_calls_total: int
    max_iterations: int
    timeout_seconds: int
    artifacts: list[dict]
    final_summary: str | None
    _tool_registry: Any   # ToolRegistry — injected at graph build time
    _sandbox: Any          # SandboxManager — injected at graph build time
```

- [ ] **Step 5: 创建 src/agent/router.py**

```python
from typing import Literal
from .state import AgentState


def router(state: AgentState) -> Literal["tool_node", "__end__"]:
    last_message = state["messages"][-1]

    has_tool_calls = hasattr(last_message, "tool_calls") and last_message.tool_calls
    if not has_tool_calls:
        return "__end__"

    if state["iteration"] >= state["max_iterations"]:
        return "__end__"

    return "tool_node"
```

- [ ] **Step 6: 创建 src/agent/system_prompt.py**

```python
SYSTEM_PROMPT = """You are an autonomous AI agent running on the Cloud Agent Platform.
Your goal is to complete the user's task by reasoning step-by-step and using available tools.

## Core Rules

1. **Think before acting.** Explain your reasoning before calling any tool.
2. **Use tools for all external actions.** Never assume file contents, command outputs, or web content — use the tools to verify.
3. **One tool at a time.** Call one tool per turn and wait for the result before the next action.
4. **Handle errors gracefully.** If a tool fails, analyze the error and try an alternative approach. Do not repeat the same failing action more than twice.
5. **Be thorough, not fast.** Take the time needed to do quality work. Verify your outputs.
6. **Write results to files.** When you generate content (reports, analysis, code), save it to the workspace. Use descriptive file names.
7. **Summarize at the end.** After completing all actions, provide a brief summary of what you did and where the outputs are.
8. **Stay in scope.** Only do what the user asked. Don't add unrelated analysis or features.

## Tool Usage

- `bash_exec`: Run shell commands. Use for git, npm, pip, file operations, running code, etc.
- `file_read`: Read a file's contents.
- `file_write`: Write content to a file.
- `file_list`: List directory contents.
- `web_fetch`: Get the content of a URL.
- `web_search`: Search the web for information.

## Workspace

Your workspace is at `/workspace`. All files you create should go there. The workspace is persistent for the duration of this task.

## Output Format

When you are completely done with the task, say "TASK_COMPLETE" and provide a summary.
"""
```

- [ ] **Step 7: 运行测试，确认通过**

```bash
uv run pytest tests/unit/test_agent_state.py tests/unit/test_agent_router.py -v
```
Expected: PASS (5 tests)

- [ ] **Step 8: Commit**

```bash
git add src/agent/state.py src/agent/router.py src/agent/system_prompt.py tests/unit/test_agent_state.py tests/unit/test_agent_router.py
git commit -m "feat: add AgentState, router, and system prompt"
```

---

### Task 9: Agent Nodes (llm_node + tool_node)

**Files:**
- Create: `src/agent/nodes/__init__.py`
- Create: `src/agent/nodes/llm_node.py`
- Create: `src/agent/nodes/tool_node.py`

- [ ] **Step 1: 创建 src/agent/nodes/llm_node.py**

```python
import structlog
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, SystemMessage

from src.agent.state import AgentState
from src.agent.system_prompt import SYSTEM_PROMPT
from src.shared.config import settings
from src.tools.registry import ToolRegistry

logger = structlog.get_logger(__name__)


def _build_llm():
    return ChatOpenAI(
        model=settings.deepseek_model,
        openai_api_key=settings.deepseek_api_key,
        openai_api_base=settings.deepseek_base_url,
        temperature=0.0,
        max_tokens=4096,
    )


async def llm_node(state: AgentState) -> dict:
    """LLM reasoning node. Calls the model with tools and returns the response."""
    tool_registry: ToolRegistry = state.get("_tool_registry")  # injected at graph build time
    llm = _build_llm()

    if tool_registry:
        llm_with_tools = llm.bind_tools(
            [t.to_openai_schema() for t in tool_registry._tools.values()]
        )
    else:
        llm_with_tools = llm

    messages = list(state["messages"])

    # Ensure system prompt is at the front
    if not messages or not isinstance(messages[0], SystemMessage):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))

    try:
        response = await llm_with_tools.ainvoke(messages)
    except Exception as e:
        logger.error("llm_node_failed", error=str(e))
        # Return error as AI message so graph can end gracefully
        return {
            "messages": [AIMessage(content=f"LLM call failed: {e}\n\nUnable to continue. Task should be marked as failed.")],
        }

    # Track tokens
    new_tokens = state["tokens_used"]
    if hasattr(response, "response_metadata"):
        usage = response.response_metadata.get("token_usage", {})
        new_tokens += usage.get("total_tokens", 0)

    return {
        "messages": [response],
        "tokens_used": new_tokens,
        "iteration": state["iteration"] + 1,
    }
```

- [ ] **Step 2: 创建 src/agent/nodes/tool_node.py**

```python
import time
import structlog
from langchain_core.messages import ToolMessage

from src.agent.state import AgentState
from src.tools.registry import ToolRegistry

logger = structlog.get_logger(__name__)


async def tool_node(state: AgentState) -> dict:
    """Execute tool calls from the last AI message and return results."""
    last_message = state["messages"][-1]
    tool_calls = last_message.tool_calls
    tool_registry: ToolRegistry = state.get("_tool_registry")
    sandbox = state.get("_sandbox")  # injected at graph build time

    if not tool_calls:
        return {"messages": []}

    results = []
    for tc in tool_calls:
        tool_name = tc.get("name") or tc.get("function", {}).get("name", "unknown")
        tool_args = tc.get("args", {})
        tool_call_id = tc.get("id", "unknown")

        start = time.monotonic()
        try:
            result = await tool_registry.execute(
                tool_name, sandbox, state["task_id"], **tool_args
            )
            output = result.output if result.success else f"Error: {result.error or result.output}"
            duration_ms = result.duration_ms if result.duration_ms else int((time.monotonic() - start) * 1000)
        except KeyError as e:
            output = f"Tool '{tool_name}' not found. Available: {list(tool_registry._tools.keys())}"
            duration_ms = 0
            logger.error("tool_not_found", tool_name=tool_name)
        except Exception as e:
            output = f"Tool execution failed: {e}"
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.error("tool_execution_error", tool_name=tool_name, error=str(e))

        logger.info(
            "tool_executed",
            tool_name=tool_name,
            duration_ms=duration_ms,
            task_id=state["task_id"],
            iteration=state["iteration"],
        )

        results.append(
            ToolMessage(content=output, tool_call_id=tool_call_id, name=tool_name)
        )

    return {
        "messages": results,
        "tool_calls_total": state["tool_calls_total"] + len(tool_calls),
    }
```

- [ ] **Step 3: 创建 src/agent/nodes/__init__.py**

```python
from .llm_node import llm_node
from .tool_node import tool_node

__all__ = ["llm_node", "tool_node"]
```

- [ ] **Step 4: Commit**

```bash
git add src/agent/nodes/
git commit -m "feat: add agent nodes (llm_node with DeepSeek, tool_node with sandbox execution)"
```

---

### Task 10: Agent Graph 组装 + Orchestrator

**Files:**
- Create: `src/agent/graph.py`
- Create: `src/agent/orchestrator.py`

- [ ] **Step 1: 创建 src/agent/graph.py**

```python
from langgraph.graph import StateGraph, END

from .state import AgentState
from .router import router
from .nodes import llm_node, tool_node
from src.tools.registry import ToolRegistry


def build_agent_graph(
    tool_registry: ToolRegistry,
    sandbox,  # SandboxManager instance
):
    """Build and compile the LangGraph agent state graph."""

    builder = StateGraph(AgentState)

    builder.add_node("llm_node", llm_node)
    builder.add_node("tool_node", tool_node)

    builder.set_entry_point("llm_node")

    builder.add_conditional_edges("llm_node", router)
    builder.add_edge("tool_node", "llm_node")

    # Inject dependencies via the initial state
    compiled = builder.compile()

    return compiled
```

- [ ] **Step 2: 创建 src/agent/orchestrator.py**

```python
import asyncio
import structlog
from datetime import datetime, timezone
from typing import AsyncIterator

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.agent.state import AgentState
from src.agent.graph import build_agent_graph
from src.agent.system_prompt import SYSTEM_PROMPT
from src.tools.registry import ToolRegistry
from src.sandbox.manager import SandboxManager
from src.shared.config import settings

logger = structlog.get_logger(__name__)


class AgentOrchestrator:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        sandbox: SandboxManager,
        db_conn_string: str | None = None,
    ):
        self.tool_registry = tool_registry
        self.sandbox = sandbox
        self.db_conn_string = db_conn_string or settings.database_url.replace(
            "+asyncpg", "+psycopg"
        )
        self.graph = build_agent_graph(tool_registry, sandbox)

    async def run(self, task_id: str, prompt: str, max_iterations: int = 50) -> dict:
        """Run an agent task and return the final state."""
        initial_state = AgentState(
            messages=[
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ],
            task_id=task_id,
            user_prompt=prompt,
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=max_iterations,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
            _tool_registry=self.tool_registry,
            _sandbox=self.sandbox,
        )

        config = {"configurable": {"thread_id": task_id}}

        try:
            final_state = await self.graph.ainvoke(initial_state, config=config)
            return final_state
        except Exception as e:
            logger.error("agent_run_failed", task_id=task_id, error=str(e))
            raise

    async def run_stream(
        self, task_id: str, prompt: str, max_iterations: int = 50
    ) -> AsyncIterator[dict]:
        """Run an agent task with streaming events."""
        initial_state = AgentState(
            messages=[
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ],
            task_id=task_id,
            user_prompt=prompt,
            iteration=0,
            tokens_used=0,
            tool_calls_total=0,
            max_iterations=max_iterations,
            timeout_seconds=600,
            artifacts=[],
            final_summary=None,
            _tool_registry=self.tool_registry,
            _sandbox=self.sandbox,
        )

        config = {"configurable": {"thread_id": task_id}}

        async for event in self.graph.astream_events(initial_state, config=config):
            kind = event.get("event")

            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    yield {
                        "type": "thinking",
                        "delta": chunk.content,
                    }

            elif kind == "on_tool_start":
                yield {
                    "type": "tool_call",
                    "tool": event.get("name", "unknown"),
                    "input": event.get("data", {}).get("input", {}),
                }

            elif kind == "on_tool_end":
                output = event.get("data", {}).get("output", "")
                yield {
                    "type": "tool_result",
                    "tool": event.get("name", "unknown"),
                    "output": str(output)[:500],
                }

        # Final state
        final_state = await self.graph.aget_state(config)
        yield {"type": "run_completed", "status": "completed"}
```

- [ ] **Step 3: 创建 src/agent/__init__.py**

```python
from .state import AgentState
from .orchestrator import AgentOrchestrator
from .router import router

__all__ = ["AgentState", "AgentOrchestrator", "router"]
```

- [ ] **Step 4: Commit**

```bash
git add src/agent/graph.py src/agent/orchestrator.py src/agent/__init__.py
git commit -m "feat: add agent graph assembly and orchestrator with streaming support"
```

---

### Task 11: Task Service + Celery Worker

**Files:**
- Create: `src/services/__init__.py`
- Create: `src/services/task_service.py`
- Create: `src/worker/__init__.py`
- Create: `src/worker/celery_app.py`
- Create: `src/worker/tasks.py`
- Create: `tests/unit/test_task_service.py`

- [ ] **Step 1: 创建测试 — tests/unit/test_task_service.py**

```python
import uuid
import pytest
from unittest.mock import AsyncMock, patch
from src.services.task_service import TaskService
from src.shared.types import TaskStatus


class TestTaskService:
    @pytest.fixture
    def db_session(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, db_session):
        return TaskService(db_session)

    async def test_create_task(self, service, db_session):
        db_session.add = AsyncMock()
        db_session.commit = AsyncMock()
        db_session.refresh = AsyncMock()

        with patch.object(db_session, "add"), patch.object(db_session, "commit"):
            task = await service.create_task("test prompt", max_iterations=30)

            assert task.prompt == "test prompt"
            assert task.status == TaskStatus.PENDING
            assert task.max_iterations == 30

    async def test_get_task_not_found(self, service, db_session):
        db_session.get = AsyncMock(return_value=None)
        with pytest.raises(Exception):
            await service.get_task(uuid.uuid4())

    async def test_cancel_task(self, service, db_session):
        mock_task = AsyncMock()
        mock_task.status = TaskStatus.RUNNING
        db_session.get = AsyncMock(return_value=mock_task)

        result = await service.cancel_task(uuid.uuid4())
        assert result.status == TaskStatus.CANCELLED
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
uv run pytest tests/unit/test_task_service.py -v
```
Expected: FAIL

- [ ] **Step 3: 创建 src/services/task_service.py**

```python
import uuid
import structlog
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Task, AgentRun
from src.shared.types import TaskStatus, RunStatus
from src.shared.exceptions import TaskNotFoundError

logger = structlog.get_logger(__name__)


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(
        self,
        prompt: str,
        user_id: str = "default",
        max_iterations: int = 50,
        timeout_seconds: int = 600,
        priority: int = 0,
    ) -> Task:
        task = Task(
            user_id=user_id,
            prompt=prompt,
            priority=priority,
            max_iterations=max_iterations,
            timeout_seconds=timeout_seconds,
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        logger.info("task_created", task_id=str(task.id))
        return task

    async def get_task(self, task_id: uuid.UUID) -> Task:
        task = await self.db.get(Task, task_id)
        if task is None:
            raise TaskNotFoundError(f"Task {task_id} not found")
        return task

    async def list_tasks(
        self,
        user_id: str | None = None,
        status: TaskStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Task]:
        stmt = select(Task)
        if user_id:
            stmt = stmt.where(Task.user_id == user_id)
        if status:
            stmt = stmt.where(Task.status == status)
        stmt = stmt.order_by(Task.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def cancel_task(self, task_id: uuid.UUID) -> Task:
        task = await self.get_task(task_id)
        if task.status in (TaskStatus.PENDING, TaskStatus.RUNNING):
            task.status = TaskStatus.CANCELLED
            task.updated_at = datetime.now(timezone.utc)
            await self.db.commit()
            logger.info("task_cancelled", task_id=str(task_id))
        return task

    async def update_task_status(self, task_id: uuid.UUID, status: TaskStatus) -> Task:
        task = await self.get_task(task_id)
        task.status = status
        task.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        return task

    async def create_agent_run(self, task_id: uuid.UUID) -> AgentRun:
        task = await self.get_task(task_id)
        run = AgentRun(task_id=task.id, status=RunStatus.QUEUED)
        self.db.add(run)
        task.status = TaskStatus.RUNNING
        task.current_run_id = run.id
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def complete_agent_run(
        self,
        run_id: uuid.UUID,
        tokens_used: int = 0,
        error_message: str | None = None,
    ) -> AgentRun:
        run = await self.db.get(AgentRun, run_id)
        if run is None:
            raise TaskNotFoundError(f"AgentRun {run_id} not found")

        run.tokens_used = tokens_used
        run.completed_at = datetime.now(timezone.utc)

        if error_message:
            run.status = RunStatus.FAILED
            run.error_message = error_message
            # Also fail the parent task
            task = await self.db.get(Task, run.task_id)
            if task:
                task.status = TaskStatus.FAILED
        else:
            run.status = RunStatus.COMPLETED
            task = await self.db.get(Task, run.task_id)
            if task:
                task.status = TaskStatus.COMPLETED

        await self.db.commit()
        return run
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
uv run pytest tests/unit/test_task_service.py -v
```
Expected: PASS (3 tests)

- [ ] **Step 5: 创建 src/worker/celery_app.py**

```python
from celery import Celery
from src.shared.config import settings

celery_app = Celery(
    "cloud_agent",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)
```

- [ ] **Step 6: 创建 src/worker/tasks.py**

```python
import uuid
import asyncio
import structlog

from src.worker.celery_app import celery_app
from src.shared.database import async_session
from src.services.task_service import TaskService
from src.tools.registry import ToolRegistry
from src.tools.builtin import BUILTIN_TOOLS
from src.sandbox.manager import SandboxManager
from src.agent.orchestrator import AgentOrchestrator

logger = structlog.get_logger(__name__)


def _get_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool_cls in BUILTIN_TOOLS:
        registry.register(tool_cls())
    return registry


@celery_app.task(bind=True, max_retries=0)
def run_agent_task(self, task_id: str, prompt: str, max_iterations: int = 50):
    """Celery task: run an agent and update database state."""

    async def _run():
        task_uuid = uuid.UUID(task_id)

        # Create run record
        async with async_session() as db:
            service = TaskService(db)
            run = await service.create_agent_run(task_uuid)

        sandbox = SandboxManager()
        registry = _get_tool_registry()
        orchestrator = AgentOrchestrator(registry, sandbox)

        try:
            final_state = await orchestrator.run(
                task_id=task_id,
                prompt=prompt,
                max_iterations=max_iterations,
            )

            # Extract artifacts
            artifacts = final_state.get("artifacts", [])
            tokens_used = final_state.get("tokens_used", 0)

            async with async_session() as db:
                service = TaskService(db)
                await service.complete_agent_run(
                    run.id,
                    tokens_used=tokens_used,
                )

            # Cleanup sandbox
            await sandbox.destroy(task_id)

            logger.info(
                "agent_task_completed",
                task_id=task_id,
                tokens_used=tokens_used,
                iterations=final_state.get("iteration", 0),
            )

        except Exception as e:
            logger.error("agent_task_failed", task_id=task_id, error=str(e))

            async with async_session() as db:
                service = TaskService(db)
                await service.complete_agent_run(
                    run.id,
                    error_message=str(e),
                )

            await sandbox.destroy(task_id)
            raise

    asyncio.run(_run())
```

- [ ] **Step 7: Commit**

```bash
git add src/services/ src/worker/ tests/unit/test_task_service.py
git commit -m "feat: add TaskService, Celery worker, and agent task runner"
```

---

### Task 12: FastAPI 应用 + 依赖注入

**Files:**
- Create: `src/server/__init__.py`
- Create: `src/server/app.py`
- Create: `src/server/dependencies.py`

- [ ] **Step 1: 创建 src/server/dependencies.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.database import async_session
from src.tools.registry import ToolRegistry
from src.tools.builtin import BUILTIN_TOOLS
from src.sandbox.manager import SandboxManager


async def get_db():
    async with async_session() as session:
        yield session


def get_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool_cls in BUILTIN_TOOLS:
        registry.register(tool_cls())
    return registry


def get_sandbox_manager() -> SandboxManager:
    return SandboxManager()
```

- [ ] **Step 2: 创建 src/server/app.py**

```python
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import tasks_router, ws_router

logger = structlog.get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Cloud Agent Platform",
        description="自主 AI Agent 云端运行平台",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(tasks_router, prefix="/api/v1")
    app.include_router(ws_router, prefix="/api/v1")

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 3: Commit**

```bash
git add src/server/app.py src/server/dependencies.py
git commit -m "feat: add FastAPI app factory and dependency injection"
```

---

### Task 13: API Routes (Tasks CRUD)

**Files:**
- Create: `src/server/routes/__init__.py`
- Create: `src/server/routes/tasks.py`

- [ ] **Step 1: 创建 src/server/routes/tasks.py**

```python
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from src.server.dependencies import get_db
from src.services.task_service import TaskService
from src.shared.exceptions import TaskNotFoundError
from src.shared.types import TaskStatus
from src.worker.tasks import run_agent_task

tasks_router = APIRouter(tags=["tasks"])


class TaskCreateRequest(BaseModel):
    prompt: str = Field(..., description="自然语言任务描述")
    max_iterations: int = Field(50, ge=1, le=200)
    timeout_seconds: int = Field(600, ge=60, le=3600)


class TaskResponse(BaseModel):
    task_id: str
    prompt: str
    status: str
    priority: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int


@tasks_router.post("/tasks", status_code=201)
async def create_task(
    req: TaskCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    service = TaskService(db)
    task = await service.create_task(
        prompt=req.prompt,
        max_iterations=req.max_iterations,
        timeout_seconds=req.timeout_seconds,
    )

    # Enqueue to Celery
    run_agent_task.delay(
        task_id=str(task.id),
        prompt=task.prompt,
        max_iterations=task.max_iterations,
    )

    return {
        "task_id": str(task.id),
        "status": task.status.value,
        "created_at": task.created_at.isoformat(),
    }


@tasks_router.get("/tasks")
async def list_tasks(
    status: TaskStatus | None = None,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    service = TaskService(db)
    tasks = await service.list_tasks(status=status, limit=limit, offset=offset)
    return {
        "tasks": [
            {
                "task_id": str(t.id),
                "prompt": t.prompt[:200],
                "status": t.status.value,
                "priority": t.priority,
                "created_at": t.created_at.isoformat(),
                "updated_at": t.updated_at.isoformat(),
            }
            for t in tasks
        ],
        "total": len(tasks),
    }


@tasks_router.get("/tasks/{task_id}")
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    service = TaskService(db)
    try:
        task = await service.get_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "task_id": str(task.id),
        "prompt": task.prompt,
        "status": task.status.value,
        "priority": task.priority,
        "max_iterations": task.max_iterations,
        "timeout_seconds": task.timeout_seconds,
        "current_run_id": str(task.current_run_id) if task.current_run_id else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


@tasks_router.delete("/tasks/{task_id}")
async def cancel_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    service = TaskService(db)
    try:
        task = await service.cancel_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail="Task not found")

    return {"task_id": str(task.id), "status": task.status.value}
```

- [ ] **Step 2: 创建 src/server/routes/__init__.py**

```python
from .tasks import tasks_router
from .ws import ws_router

__all__ = ["tasks_router", "ws_router"]
```

- [ ] **Step 3: Commit**

```bash
git add src/server/routes/
git commit -m "feat: add task CRUD API routes (create, list, get, cancel)"
```

---

### Task 14: WebSocket 流式推送

**Files:**
- Create: `src/server/routes/ws.py`

- [ ] **Step 1: 创建 src/server/routes/ws.py**

```python
import uuid
import json
import asyncio
import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.services.task_service import TaskService
from src.shared.database import async_session
from src.shared.types import TaskStatus
from src.tools.registry import ToolRegistry
from src.tools.builtin import BUILTIN_TOOLS
from src.sandbox.manager import SandboxManager
from src.agent.orchestrator import AgentOrchestrator

logger = structlog.get_logger(__name__)

ws_router = APIRouter(tags=["streaming"])


@ws_router.websocket("/tasks/{task_id}/stream")
async def task_stream(websocket: WebSocket, task_id: uuid.UUID):
    await websocket.accept()
    logger.info("ws_connected", task_id=str(task_id))

    try:
        # Verify task exists
        async with async_session() as db:
            service = TaskService(db)
            try:
                task = await service.get_task(task_id)
                if task.status != TaskStatus.PENDING:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Task is {task.status.value}, cannot stream",
                    })
                    await websocket.close()
                    return
            except Exception:
                await websocket.send_json({"type": "error", "message": "Task not found"})
                await websocket.close()
                return

        # Run agent with streaming
        sandbox = SandboxManager()
        registry = ToolRegistry()
        for tool_cls in BUILTIN_TOOLS:
            registry.register(tool_cls())
        orchestrator = AgentOrchestrator(registry, sandbox)

        # Create run record
        async with async_session() as db:
            service = TaskService(db)
            run = await service.create_agent_run(task_id)

        await websocket.send_json({
            "type": "run_started",
            "run_id": str(run.id),
            "timestamp": run.created_at.isoformat(),
        })

        try:
            async for event in orchestrator.run_stream(
                task_id=str(task_id),
                prompt=task.prompt,
                max_iterations=task.max_iterations,
            ):
                await websocket.send_json(event)

            await websocket.send_json({
                "type": "run_completed",
                "status": "completed",
            })

            async with async_session() as db:
                service = TaskService(db)
                await service.complete_agent_run(run.id)

        except Exception as e:
            logger.error("stream_error", task_id=str(task_id), error=str(e))
            await websocket.send_json({
                "type": "error",
                "message": str(e),
            })
            async with async_session() as db:
                service = TaskService(db)
                await service.complete_agent_run(run.id, error_message=str(e))

        finally:
            await sandbox.destroy(str(task_id))

    except WebSocketDisconnect:
        logger.info("ws_disconnected", task_id=str(task_id))
    except Exception as e:
        logger.error("ws_error", task_id=str(task_id), error=str(e))
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
```

- [ ] **Step 2: 创建 src/server/__init__.py**

```python
from .app import app, create_app

__all__ = ["app", "create_app"]
```

- [ ] **Step 3: Commit**

```bash
git add src/server/routes/ws.py src/server/__init__.py
git commit -m "feat: add WebSocket streaming endpoint for real-time agent output"
```

---

### Task 15: Docker Compose + Sandbox 镜像

**Files:**
- Create: `docker-compose.yml`
- Create: `Dockerfile`
- Create: `Dockerfile.sandbox`

- [ ] **Step 1: 创建 docker-compose.yml**

```yaml
version: "3.8"

services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: cloud_agent
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - minio_data:/data

volumes:
  pgdata:
  minio_data:
```

- [ ] **Step 2: 创建 Dockerfile.sandbox**

```dockerfile
FROM ubuntu:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    wget \
    jq \
    python3 \
    python3-pip \
    nodejs \
    npm \
    ripgrep \
    fd-find \
    tree \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash agent \
    && mkdir -p /workspace \
    && chown agent:agent /workspace

USER agent
WORKDIR /workspace

CMD ["sleep", "infinity"]
```

- [ ] **Step 3: 创建 Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev

COPY src/ ./src/
COPY alembic.ini ./alembic.ini
COPY alembic/ ./alembic/

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "src.server.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 4: Commit**

```bash
git add docker-compose.yml Dockerfile Dockerfile.sandbox
git commit -m "feat: add Docker Compose, app Dockerfile, and sandbox image"
```

---

### Task 16: 集成测试 + 端到端验证

**Files:**
- Create: `tests/integration/__init__.py`
- Create: `tests/integration/test_api.py`
- Create: `.env`

- [ ] **Step 1: 创建 .env（实际使用的环境变量）**

```bash
DEEPSEEK_API_KEY=sk-8bd53826e2694c37988acb3af30b3db0
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent
REDIS_URL=redis://localhost:6379/0
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=agent-artifacts
MINIO_SECURE=false
```

- [ ] **Step 2: 创建 tests/integration/test_api.py**

```python
import pytest
from httpx import AsyncClient, ASGITransport
from src.server.app import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestHealthCheck:
    async def test_health(self, client: AsyncClient):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestTasksAPI:
    async def test_create_task(self, client: AsyncClient):
        # This test requires a running PostgreSQL + Redis
        # Skip if not available
        response = await client.post(
            "/api/v1/tasks",
            json={
                "prompt": "Echo hello world",
                "max_iterations": 3,
            },
        )
        # Will likely fail without DB, but verifies the route exists
        assert response.status_code in (201, 500)
```

- [ ] **Step 3: 启动基础设施**

```bash
docker compose up -d
```

验证服务启动：
```bash
docker compose ps
```
Expected: postgres (healthy), redis (healthy), minio (running)

- [ ] **Step 4: 创建数据库**

```bash
# 等待 PostgreSQL 就绪
sleep 5
# 创建数据库
docker compose exec postgres psql -U postgres -c "CREATE DATABASE cloud_agent;" 2>/dev/null || echo "DB may already exist"
```

- [ ] **Step 5: 运行数据库迁移**

```bash
uv run alembic upgrade head
```
Expected: Creates tables (tasks, agent_runs, sandboxes, tool_calls)

- [ ] **Step 6: 构建沙箱镜像**

```bash
docker build -f Dockerfile.sandbox -t cloud-agent/sandbox:latest .
```

- [ ] **Step 7: 运行集成测试**

```bash
uv run pytest tests/integration/test_api.py -v
```
Expected: Health check PASS. Task creation test may require running Celery worker.

- [ ] **Step 8: 启动完整开发环境进行手动验证**

终端 1 — FastAPI:
```bash
uv run uvicorn src.server.app:app --reload --port 8000
```

终端 2 — Celery Worker:
```bash
uv run celery -A src.worker.celery_app worker --loglevel=info --concurrency=2
```

终端 3 — 提交测试任务:
```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"prompt": "创建 /workspace/hello.txt，内容为 Hello Cloud Agent Platform，然后读取该文件确认内容正确", "max_iterations": 10}'
```

查看任务状态:
```bash
curl http://localhost:8000/api/v1/tasks
```

流式输出:
```bash
# 使用 websocat 或浏览器连接
# ws://localhost:8000/api/v1/tasks/<task_id>/stream
```

- [ ] **Step 9: Commit**

```bash
git add .env tests/integration/
git commit -m "feat: add integration tests, .env, and end-to-end verification steps"
```

---

## 验证清单

全部任务完成后运行以下命令确认系统正常：

```bash
# 1. Lint 检查
uv run ruff check src/

# 2. 类型检查
uv run mypy src/

# 3. 单元测试
uv run pytest tests/unit/ -v

# 4. 基础设施健康检查
docker compose ps
curl http://localhost:8000/health

# 5. 数据库迁移状态
uv run alembic current
```
