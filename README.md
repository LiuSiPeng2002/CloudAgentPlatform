# ☁️ Cloud Agent Platform

用户提交自然语言任务，平台启动自主 AI Agent 在云端隔离环境（Docker / 本地沙箱）中执行——LLM 推理 + 工具调用循环迭代——最终返回结果。对标 Claude Code 的云端多租户版本。

## 截图

打开 `http://localhost:7860` 即可使用：

```
┌─────────────────────────────────────────────────┐
│        ☁️  Cloud Agent Platform                  │
│   提交自然语言任务 · AI Agent 自动执行             │
├─────────────────────────────────────────────────┤
│  ┌────────────────────────────┐  [轮次] [▶ 提交] │
│  │  描述你的任务...             │                 │
│  └────────────────────────────┘                 │
│         ⚡ 执行中                          ID:xxx │
├──────────────────┬──────────────────────────────┤
│   🧠 思考过程     │   🔧 工具调用                │
│   (实时流式输出)  │   🔧 bash_exec              │
│                  │   git clone ...              │
│                  │   → Cloning into...          │
├──────────────────┴──────────────────────────────┤
│   📊 执行结果                                    │
│   包含完整的分析报告、文件路径和结论               │
└─────────────────────────────────────────────────┘
```

## 架构

```
用户 → Gradio UI / FastAPI (REST + WebSocket)
                    │
                    ▼
          Agent Orchestrator (LangGraph StateGraph)
            ├── LLM Gateway  (DeepSeek API)
            ├── Sandbox      (Docker / Local)
            ├── Tool Registry (6 个内置工具)
            └── Background Task (asyncio / Celery)
                    │
                    ▼
            PostgreSQL + Redis + MinIO
```

**核心模块：**

| 模块 | 路径 | 职责 |
|------|------|------|
| Server | `src/server/` | FastAPI REST + WebSocket API |
| Agent | `src/agent/` | LangGraph 编排引擎（StateGraph + nodes + router）|
| LLM | `src/llm/` | DeepSeek API 统一网关（重试、流式、限流）|
| Sandbox | `src/sandbox/` | Docker 容器隔离 / 本地子进程执行 |
| Tools | `src/tools/` | 工具注册中心 + 6 个内置工具 |
| Models | `src/models/` | SQLAlchemy 数据模型 + Alembic 迁移 |
| UI | `src/ui/` | Gradio 实时流式交互界面 |

## 技术栈

| 层 | 选型 |
|----|------|
| 语言 | Python 3.12+ |
| 包管理 | uv |
| Web 框架 | FastAPI + uvicorn |
| Agent 引擎 | LangGraph + LangChain |
| LLM | DeepSeek API（OpenAI 兼容接口） |
| 数据库 | PostgreSQL + SQLAlchemy 2.0 (async) |
| 缓存/队列 | Redis + Celery |
| 沙箱 | Docker / 本地子进程 |
| 对象存储 | MinIO (S3 兼容) |
| 日志 | structlog |
| UI | Gradio 6.x |
| Lint | ruff + mypy |

## 快速开始

### 1. 环境准备

```bash
# Python 虚拟环境
E:\Anaconda\Scripts\conda.exe create -n cloud-agent python=3.12 -y
E:\Anaconda\Scripts\conda.exe activate cloud-agent
pip install uv

# 安装依赖
uv sync
```

### 2. 配置 .env

```bash
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent
REDIS_URL=redis://localhost:6379/0
```

### 3. 启动

**方式 A：Gradio UI（推荐，无需外部服务）**

```bash
PYTHONPATH=. uv run python src/ui/app.py
# 打开 http://localhost:7860
```

**效果**

![image-20260617131920747](img/image-20260617131920747.png)

**方式 B：CLI 直接运行**

```bash
PYTHONPATH=. uv run python run_agent.py "你的任务描述"
```

**方式 C：完整 API 服务（需要 PostgreSQL + Redis）**

```bash
# 终端 1：基础设施
docker compose up -d

# 终端 2：API 服务
uv run uvicorn src.server.app:app --reload --port 8000

# 终端 3：任务队列
uv run celery -A src.worker.celery_app worker --loglevel=info --pool=threads

# 提交任务
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"prompt": "你的任务", "max_iterations": 10}'
```

## API 文档

服务启动后访问 `http://localhost:8000/docs` (Swagger UI)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/tasks` | 提交任务 |
| GET | `/api/v1/tasks` | 任务列表 |
| GET | `/api/v1/tasks/:id` | 任务详情（含执行结果） |
| DELETE | `/api/v1/tasks/:id` | 取消任务 |
| WS | `/api/v1/tasks/:id/stream` | 实时流式输出 |

## 内置工具

| 工具 | 功能 |
|------|------|
| `bash_exec` | 执行 Shell 命令 |
| `file_read` | 读取文件内容 |
| `file_write` | 写入文件 |
| `file_list` | 列出目录 |
| `web_fetch` | HTTP 请求 |
| `web_search` | 网络搜索 |

## 开发命令

```bash
# Lint
uv run ruff check src/

# 类型检查
uv run mypy src/

# 单元测试
uv run pytest tests/unit/ -v

# 数据库迁移
PYTHONPATH=. uv run python -m alembic upgrade head
```

## 项目结构

```
cloud-agent-platform/
├── src/
│   ├── server/           # FastAPI 入口（routes, WebSocket, DI）
│   ├── agent/            # LangGraph 编排引擎
│   │   ├── graph.py      #   StateGraph 组装
│   │   ├── orchestrator.py # 编排器（run + stream）
│   │   ├── nodes/        #   llm_node + tool_node
│   │   ├── state.py      #   AgentState TypedDict
│   │   ├── router.py     #   条件路由
│   │   └── system_prompt.py # System Prompt
│   ├── llm/              # DeepSeek Gateway
│   ├── sandbox/          # Docker / Local 沙箱
│   ├── tools/            # 工具注册 + 6 个内置工具
│   ├── models/           # SQLAlchemy 数据模型
│   ├── services/         # 业务逻辑层
│   ├── worker/           # Celery Worker
│   ├── ui/               # Gradio 交互界面
│   └── shared/           # 配置、数据库、异常、类型
├── tests/
│   ├── unit/             # 27 个单元测试
│   └── integration/      # 集成测试
├── docs/superpowers/     # 设计规范 + 实现计划
├── docker-compose.yml    # PostgreSQL + Redis + MinIO
├── Dockerfile            # 应用镜像
├── Dockerfile.sandbox    # 沙箱镜像
└── run_agent.py          # CLI 快速运行脚本
```

## License

MIT
