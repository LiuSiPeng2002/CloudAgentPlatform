# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Cloud Agent Platform — 用户提交自然语言任务，平台在云端 Docker 隔离环境中运行自主 Agent（LLM 推理 + 工具调用循环），返回结果。对标 Claude Code 的云端多租户版本。

## Architecture

**方案：模块化单体 + Docker 沙箱**

```
用户 → FastAPI (REST + WebSocket)
         │
         ▼
  Agent Orchestrator (LangGraph StateGraph)
    ├── LLM Gateway (DeepSeek API，OpenAI 兼容接口)
    ├── Sandbox Manager (Docker 容器隔离，每任务独立容器)
    ├── Tool Registry (bash、文件读写、web_fetch 等)
    └── Celery Worker (Redis 队列异步消费)
         │
         ▼
  PostgreSQL + Redis + MinIO
```

**核心模块：** `src/server/` (API入口) → `src/agent/` (编排引擎) → `src/llm/` (模型网关) + `src/sandbox/` (沙箱) + `src/tools/` (工具注册)

**Agent Loop：** LangGraph StateGraph — `llm_node → router → tool_node → llm_node` 循环，`end_turn` 退出。每轮自动存 Checkpoint 到 PostgreSQL，支持断点续传。

详细设计见 `docs/superpowers/specs/2026-06-16-cloud-agent-platform-design.md`。

## Tech Stack

| 层 | 选型 |
|----|------|
| 语言 | Python 3.12+ (Anaconda venv 管理) |
| 包管理 | uv (pip 替代，Rust 极速) |
| Web 框架 | FastAPI + uvicorn |
| Agent 引擎 | LangGraph + LangChain |
| LLM SDK | openai-sdk（调用 DeepSeek API） |
| Sandbox | docker-py |
| 任务队列 | Celery + Redis |
| 数据库 | PostgreSQL + SQLAlchemy 2.0 (async) + Alembic |
| 对象存储 | MinIO (S3 兼容) + boto3 |
| 日志 | structlog |
| 配置 | Pydantic Settings（API Key 从 .env 读取） |
| Lint/类型 | ruff + mypy |

## Environment Setup

### 1. Python 虚拟环境（Anaconda）

```bash
# 使用 E:\Anaconda 创建虚拟环境
E:\Anaconda\Scripts\conda.exe create -n cloud-agent python=3.12 -y
E:\Anaconda\Scripts\conda.exe activate cloud-agent

# 安装 uv 包管理器
pip install uv
```

### 2. 外部服务（需要自行安装）

项目依赖 PostgreSQL、Redis、MinIO。使用 Docker Compose 一键启动：

```bash
docker compose up -d
```

Docker Compose 会启动：
- PostgreSQL 16（端口 5432）
- Redis 7（端口 6379）
- MinIO（端口 9000 API + 9001 Console）

### 3. 环境变量（.env）

```bash
# LLM
DEEPSEEK_API_KEY=sk-8bd53826e2694c37988acb3af30b3db0
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro          # 主模型，可用 deepseek-v4-flash

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent

# Redis
REDIS_URL=redis://localhost:6379/0

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=agent-artifacts
```

## LLM Configuration

使用 **DeepSeek API**（OpenAI 兼容接口）：

| 参数 | 值 |
|------|-----|
| base_url | `https://api.deepseek.com` |
| 可用模型 | `deepseek-v4-pro`（推荐）, `deepseek-v4-flash` |
| 旧模型 | `deepseek-chat`, `deepseek-reasoner`（2026/07/24 弃用，勿用） |

> Anthropic 兼容接口（`https://api.deepseek.com/anthropic`）备选，优先使用 OpenAI 兼容接口。

## Development Commands

```bash
# 安装依赖
uv sync

# 启动开发环境（PostgreSQL + Redis + MinIO）
docker compose up -d

# 数据库迁移
alembic upgrade head

# 运行 FastAPI 开发服务器
uv run uvicorn src.server.app:app --reload --port 8000

# 运行 Celery Worker
uv run celery -A src.worker.celery_app worker --loglevel=info --concurrency=4

# Lint + 类型检查
uv run ruff check src/
uv run mypy src/

# 运行全部测试
uv run pytest tests/ -v

# 运行单个测试
uv run pytest tests/unit/test_agent.py::test_llm_node -v

# 运行集成测试（需要 Docker）
uv run pytest tests/integration/ -v
```

## Key Design Decisions

- **LangGraph 而非自研：** LangGraph 免费提供断点续传（Checkpointer）、人工审批（interrupt）、子任务编排（Send），节省 1000+ 行胶水代码
- **DeepSeek 而非 Anthropic/OpenAI 直连：** 使用 DeepSeek API 的 OpenAI 兼容接口，性价比高且兼容性好
- **Docker 而非 Firecracker：** Docker 容器隔离对当前需求足够，Firecracker 增加运维复杂度但收益有限
- **模块化单体而非微服务：** 模块通过接口隔离（`ISandboxManager`、`ILLMGateway` 等），未来可独立部署。当前单体部署降低开发调试成本
- **Agent 以非 root 用户运行：** `no_new_privileges` + `cap_drop ALL` + seccomp，最小权限原则

## Sandbox Security

每个 Agent 任务创建独立 Docker 容器：CPU 2c / 内存 4G / PID 100 / 命令超时 60s / 零特权 / 非 root 用户 / 隔离网络 / 任务结束自动清理（提取产出文件到 MinIO → 停容器 → 删 Volume）
