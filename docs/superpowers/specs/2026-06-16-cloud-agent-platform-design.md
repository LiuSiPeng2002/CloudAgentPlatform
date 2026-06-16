# Cloud Agent Platform — 设计规范

**日期：** 2026-06-16
**状态：** 已批准
**方案：** 方案 A — 模块化单体 + Docker 沙箱

---

模型环境：Anthropic / OpenAI 统一适配
   PARAM	VALUE
    base_url (OpenAI)	https://api.deepseek.com
    base_url (Anthropic)	https://api.deepseek.com/anthropic
    api_key	sk-8bd53826e2694c37988acb3af30b3db0
    model*	deepseek-v4-flash
            deepseek-v4-pro
            deepseek-chat (将于 2026/07/24 弃用)
            deepseek-reasoner (将于 2026/07/24 弃用)
python环境使用E:\Anaconda创建虚拟venv环境
其他环境自配，我目前没有现成的环境



## 1. 产品概述

用户提交自然语言任务（例如"读取这个仓库、找出所有 TODO、生成一份报告"），平台启动自主 Agent 在云端隔离环境中执行——调用 LLM 推理、调用工具（命令执行、文件读写等）、循环迭代直到完成，最后返回结果。

**竞品对标：** Claude Code 的云端多租户版本 + 早期 Devin 架构。

---

## 2. 架构概览

```
用户 → API Gateway (FastAPI + WebSocket)
          │
          ▼
   Agent Orchestrator (LangGraph StateGraph)
     ├── LLM Gateway (Anthropic / OpenAI 统一适配)
     ├── Sandbox Manager (Docker 容器隔离)
     ├── Tool Registry (内置 + 可扩展)
     └── Celery Worker (Redis 队列，异步消费)
          │
          ▼
   PostgreSQL + Redis + MinIO
```

**核心原则：**
- 所有模块通过接口通信，不直接依赖实现
- Agent 编排使用 LangGraph 有状态图驱动
- 每个 Agent 任务独立 Docker 沙箱，任务结束自动清理
- 通过 Celery Worker 池实现异步并行处理

---

## 3. 技术栈

| 层 | 选型 | 原因 |
|----|------|------|
| 运行时 | Python 3.12+ (Anaconda venv) | LangGraph 主力语言 |
| Web 框架 | FastAPI + uvicorn | 原生 async、自动 OpenAPI、WebSocket |
| Agent 引擎 | LangGraph + LangChain | 状态图驱动，断点续传/HITL/子任务编排 |
| LLM 集成 | openai-sdk (DeepSeek 兼容) | 通过 OpenAI 兼容接口调用 DeepSeek |
| Sandbox | docker-py | 最成熟的 Python Docker SDK |
| 任务队列 | Celery + Redis | 优先级/重试/流式支持 |
| 数据库 | PostgreSQL + SQLAlchemy 2.0 | async session、Alembic 迁移 |
| 缓存队列 | Redis | Celery broker + 会话缓存 |
| 对象存储 | MinIO (S3 兼容) + boto3 | 本地即生产 |
| 日志 | structlog | 结构化 JSON 日志 |
| 配置 | Pydantic Settings | 类型校验环境变量 |
| 包管理 | uv | Rust 极速包管理器 |
| Lint/Types | ruff + mypy | Python 生态最佳实践 |

### LLM 环境配置

使用 DeepSeek API（OpenAI 兼容接口 + Anthropic 兼容接口）：

```
# OpenAI 兼容接口
base_url:  https://api.deepseek.com
model:     deepseek-v4-pro / deepseek-v4-flash

# Anthropic 兼容接口
base_url:  https://api.deepseek.com/anthropic
model:     deepseek-v4-pro / deepseek-v4-flash
```

> API Key 通过环境变量 `DEEPSEEK_API_KEY` 注入，不写入代码。

---

## 4. 模块划分

```
src/
├── server/        FastAPI 入口（routes、WebSocket、依赖注入）
├── agent/         Agent 编排引擎（LangGraph StateGraph、nodes、router）
├── llm/           LLM Gateway（Claude/OpenAI 适配器、重试、限流）
├── sandbox/       Sandbox Manager（Docker 容器生命周期、命令执行）
├── tools/         Tool Registry（BaseTool 抽象、内置工具、结果截断）
├── models/        SQLAlchemy 数据模型（Task、AgentRun、Sandbox、ToolCall）
├── worker/        Celery Worker 入口
└── shared/        配置、数据库连接、异常类型
```

### 模块接口

```python
AgentOrchestrator  →  ISandboxManager    (ensure_sandbox, exec_command, destroy)
AgentOrchestrator  →  IToolRegistry      (get_tools, execute_tool)
AgentOrchestrator  →  ILLMGateway        (chat, stream_chat)
API Routes         →  ITaskService       (create, get, cancel, retry)
```

---

## 5. Agent Loop 设计（LangGraph）

### 状态图

```
__start__ → llm_node → 路由判断
                          ├── tool_calls → tool_node → (回到 llm_node)
                          └── end_turn  → END
```

### AgentState

```python
class AgentState(TypedDict):
    messages:          Annotated[list, add_messages]  # 消息历史
    task_id:           str
    user_prompt:       str
    iteration:         int         # 当前轮次
    tokens_used:       int         # Token 用量
    tool_calls_total:  int         # 工具调用次数
    max_iterations:    int         # 最大轮次
    timeout_seconds:   int         # 超时
    artifacts:         list[dict]  # 产出文件
    final_summary:     str | None  # 最终总结
```

### 核心逻辑

- **llm_node：** 调用 LLM（含工具定义），返回 AI 消息追加到 history
- **tool_node：** 在 Sandbox 中执行工具调用，结果截断（max 20K chars），审计入库，推 WebSocket
- **router：** 有 tool_calls → 去 tool_node；无 → END；超限 → END
- **System Prompt：** 核心配置项，定义 Agent 的行为准则、工具使用策略和输出格式要求。将在实现阶段详细设计并持续研磨
- **上下文管理：** 超过 180K token 时压缩早期内容为摘要，保留 system prompt + 最近 10 轮
- **Checkpointer：** LangGraph AsyncPostgresSaver — 每轮自动存 checkpoint，支持断点续传和重试

---

## 6. LLM Gateway

统一适配层，封装 DeepSeek API 调用（兼容 OpenAI/Anthropic 接口），含重试/限流/Token 追踪：

```python
class ILLMGateway:
    async def chat(self, messages, tools, model, max_tokens) -> AIMessage: ...
    async def stream_chat(self, messages, tools, model, max_tokens) -> AsyncIterator: ...
```

**Provider 配置：**

| Provider | base_url | 模型 |
|----------|----------|------|
| DeepSeek (OpenAI 兼容) | `https://api.deepseek.com` | `deepseek-v4-pro`, `deepseek-v4-flash` |
| DeepSeek (Anthropic 兼容) | `https://api.deepseek.com/anthropic` | `deepseek-v4-pro`, `deepseek-v4-flash` |

- 优先使用 OpenAI 兼容接口（更成熟稳定）
- API Key 通过环境变量 `DEEPSEEK_API_KEY` 注入
- 内置指数退避重试（3 次）
- 速率限制（令牌桶，每模型分开）
- Token 用量实时累计并写入 AgentRun

---

## 7. Sandbox 沙箱设计

### 容器配置

| 参数 | 值 | 目的 |
|------|-----|------|
| CPU 限制 | 2 核 | 防止资源耗尽 |
| 内存限制 | 4 GB | 防止 OOM |
| PID 限制 | 100 | 防止进程爆炸 |
| 单命令超时 | 60s | 防止死循环 |
| 空闲超时 | 300s | 自动回收闲置容器 |
| Security Opt | no-new-privileges | 禁止提权 |
| Cap Drop | ALL | 零特权运行 |
| Seccomp | 默认 Profile | 阻止危险系统调用 |
| 用户 | agent（非 root） | 最小权限 |
| 网络 | 隔离 + 出站白名单 | 只允许 GitHub/PyPI/npm 等 |
| Volume | 独立 workspace + tmpfs /tmp | 持久化工作目录，临时文件自动清 |

### 生命周期

1. Agent 首次调用工具时惰性创建容器
2. 同一任务的所有工具调用共享同一个容器
3. 任务结束时：提取 /workspace 中产出文件（匹配 `*.md`, `*.json`, `*.csv`, `*.txt`, `*.html`, `*.pdf` 等文档类型，排除 `node_modules/`, `.git/` 等目录） → 上传 MinIO → 停容器 → 删容器 → 清理 Volume

### 沙箱镜像

基于 `ubuntu:24.04`，预装 git、curl、python3、nodejs/npm、ripgrep、jq 等常用工具。以 `agent` 用户运行。

---

## 8. Tool Registry

### 内置工具

| 工具 | 功能 | 在沙箱内执行 |
|------|------|:-----------:|
| `bash_exec` | 执行 shell 命令 | ✅ |
| `file_read` | 读取文件内容 | ✅ |
| `file_write` | 写文件 | ✅ |
| `file_list` | 列出目录结构 | ✅ |
| `web_fetch` | HTTP 获取网页 | ✅ |
| `web_search` | 网络搜索 | ✅ |

### 工具接口

```python
class BaseTool(ABC):
    name: str
    description: str
    parameters: dict  # JSON Schema

    @abstractmethod
    async def execute(self, sandbox: ISandboxManager, **kwargs) -> ToolResult: ...

    def as_langchain_tool(self) -> BaseTool:  # 转 LangChain 标准工具
        ...
```

### 结果截断

所有工具输出统一截断到 20,000 字符。超出部分截尾并追加 `...（输出已截断，省略了 N 字符）`，防止撑爆上下文窗口。

---

## 9. 数据模型

### 核心实体

- **Task** — 用户提交的任务（prompt、状态、优先级、超时、最大轮次）
- **AgentRun** — 一次 Agent 执行（Task 可多次重试），记录轮次、Token 用量、LangGraph Checkpoint、错误信息
- **Sandbox** — Docker 容器记录（container_id、状态）
- **ToolCall** — 工具调用审计（工具名、输入、输出截断、耗时、成功/失败）

### 状态机

```
Task:  pending → running → completed / failed / cancelled
AgentRun: queued → running → completed / failed / cancelled
```

---

## 10. API 设计

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/tasks` | 提交任务 |
| GET | `/api/v1/tasks` | 任务列表（分页、筛选） |
| GET | `/api/v1/tasks/:id` | 任务详情（含最新 AgentRun、产出文件） |
| DELETE | `/api/v1/tasks/:id` | 取消任务 |
| POST | `/api/v1/tasks/:id/retry` | 重试失败任务 |
| WS | `/api/v1/tasks/:id/stream` | 实时流（thinking、tool_call、tool_result、error、completed） |

### WebSocket 流式事件

```
run_started → thinking* → tool_call → tool_result → (循环)
           → error? → run_completed
```

---

## 11. 任务队列与错误处理

- Celery Worker 从 Redis 消费任务，支持优先级队列、重试、延迟
- Worker 优雅关闭：收到 SIGTERM 后完成当前 Agent 任务再退出（LangGraph Checkpoint 保证不丢进度）
- LLM 调用失败：指数退避重试 3 次，仍失败则标记任务 failed
- Sandbox 崩溃：标记 AgentRun failed，原因可追溯
- 超时控制：任务级别 timeout（默认 600s），超时后强制终止并返回已有产出
- 用户取消：Agent Loop 检测取消信号 → LangGraph interrupt → 清理沙箱 → 标记 cancelled

---

## 12. 可扩展性预留

- **多 LLM 模型：** LLM Gateway 采用适配器模式，新增模型只需实现 `ILLMProvider` 接口
- **自定义工具：** Tool Registry 支持插件式注册，新工具继承 `BaseTool` 即可
- **多租户：** Task 模型已预留 `user_id`，后续加入认证层即可
- **模块拆分为微服务：** 当前模块通过接口隔离，未来可独立部署 + RPC/NATS 替代内存调用
- **K8s 迁移路径：** Sandbox Manager 可替换为 Pod 管理，LLM Gateway 可独立 Deployment + HPA
