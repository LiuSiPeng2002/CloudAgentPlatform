"""Gradio UI for Cloud Agent Platform — real-time streaming Agent interface."""

import uuid
import gradio as gr

from src.sandbox.local import LocalSandbox
from src.tools.registry import ToolRegistry
from src.tools.builtin import BUILTIN_TOOLS
from src.agent.orchestrator import AgentOrchestrator


async def run_agent_stream(prompt: str, max_iterations: int = 15):
    """Generator that yields [status_text, thinking_text, tool_text, result_text] in real-time."""

    task_id = str(uuid.uuid4())[:8]
    sandbox = LocalSandbox()
    registry = ToolRegistry()
    for tc in BUILTIN_TOOLS:
        registry.register(tc())
    orchestrator = AgentOrchestrator(registry, sandbox)

    status = f"**任务已提交** (ID: {task_id})\n\n"
    thinking = ""
    tools = ""
    result = ""

    try:
        async for event in orchestrator.run_stream(
            task_id=task_id, prompt=prompt, max_iterations=max_iterations
        ):
            kind = event.get("type")

            if kind == "thinking":
                delta = event.get("delta", "")
                thinking += delta
                yield status, thinking, tools, result

            elif kind == "tool_call":
                tool_name = event.get("tool", "unknown")
                inp = event.get("input", {})
                cmd = str(inp.get("cmd", inp))[:100]
                tools += f"\n\n**🔧 {tool_name}**\n```\n{cmd}\n```\n"
                yield status, thinking, tools, result

            elif kind == "tool_result":
                output = str(event.get("output", ""))[:300]
                tools += f"📋 `{output.strip()}`\n"
                yield status, thinking, tools, result

            elif kind == "run_completed":
                status += "✅ **执行完成**\n"
                yield status, thinking, tools, result

            elif kind == "error":
                status += f"❌ **错误**: {event.get('message', '')}\n"
                yield status, thinking, tools, result

        # Extract final result from agent messages via checkpointer
        state = orchestrator.graph.get_state({"configurable": {"thread_id": task_id}})
        if state and state.values:
            messages = state.values.get("messages", [])
            for msg in reversed(messages):
                content = getattr(msg, "content", None)
                has_tools = getattr(msg, "tool_calls", None) or getattr(msg, "additional_kwargs", {}).get("tool_calls")
                if content and not has_tools:
                    result = content
                    break

        if not result:
            result = thinking[-500:] if thinking else "(No result)"

        yield status, thinking, tools, result

    except Exception as e:
        status += f"\n❌ **执行失败**: {str(e)[:500]}"
        yield status, thinking, tools, str(e)[:1000]

    finally:
        await sandbox.destroy(task_id)


CUSTOM_CSS = """
.container { max-width: 960px; margin: auto; }
.header { text-align: center; padding: 1.5rem 0; }
.header h1 { font-size: 2rem; margin-bottom: 0.25rem; color: #1a56db; }
.header p { color: #6b7280; font-size: 1rem; }
footer { visibility: hidden; }
"""


def build_ui():
    with gr.Blocks(title="Cloud Agent Platform") as ui:
        gr.HTML("""
        <div class="header">
            <h1>☁️ Cloud Agent Platform</h1>
            <p>输入自然语言任务，AI Agent 自动执行并返回结果</p>
        </div>
        """)

        with gr.Row():
            with gr.Column(scale=3):
                prompt = gr.Textbox(
                    label="任务描述",
                    placeholder="例如：读取 https://github.com/xxx/repo，找出所有 TODO，生成一份报告",
                    lines=3,
                )
                with gr.Row():
                    max_iter = gr.Slider(3, 30, value=10, step=1, label="最大迭代次数")
                    submit_btn = gr.Button("▶ 提交任务", variant="primary")

            with gr.Column(scale=2):
                status_box = gr.Markdown(label="状态", value="等待提交任务...")

        with gr.Row():
            with gr.Column(scale=1):
                thinking_box = gr.Markdown(
                    label="🧠 Agent 思考过程",
                    value="*Agent 将在执行时实时显示思考过程...*",
                    elem_id="thinking-panel",
                )

            with gr.Column(scale=1):
                tools_box = gr.Markdown(
                    label="🔧 工具调用",
                    value="*工具调用记录将在此显示...*",
                )

        with gr.Accordion("📊 执行结果", open=True):
            result_box = gr.Markdown(
                value="*等待任务完成...*",
                elem_id="result-panel",
            )

        submit_btn.click(
            fn=run_agent_stream,
            inputs=[prompt, max_iter],
            outputs=[status_box, thinking_box, tools_box, result_box],
        )

        # Example prompts
        gr.Examples(
            examples=[
                ["执行 ls -la 并报告当前目录内容", 5],
                ["创建文件 /workspace/hello.txt，写入 'Hello World'，然后读取确认", 8],
                ["写一个 Python 脚本计算斐波那契数列前20项，保存为 fib.py 并运行", 10],
            ],
            inputs=[prompt, max_iter],
        )

    return ui


if __name__ == "__main__":
    app = build_ui()
    app.queue(default_concurrency_limit=3)
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        theme=gr.themes.Soft(),
        css=CUSTOM_CSS,
    )
