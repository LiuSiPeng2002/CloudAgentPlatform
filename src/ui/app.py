"""Gradio UI for Cloud Agent Platform — polished real-time Agent interface."""

import uuid
import gradio as gr

from src.sandbox.local import LocalSandbox
from src.tools.registry import ToolRegistry
from src.tools.builtin import BUILTIN_TOOLS
from src.agent.orchestrator import AgentOrchestrator


# ── Theme & Style ──────────────────────────────────────────────
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

* { font-family: 'Inter', system-ui, sans-serif; }

.gradio-container { max-width: 100% !important; }

/* Header */
.main-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1.8rem 2rem;
    border-radius: 16px;
    margin-bottom: 1.5rem;
    color: white;
    text-align: center;
}
.main-header h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 0.3rem 0; }
.main-header p  { font-size: 0.95rem; opacity: 0.9; margin: 0; }

/* Input area */
.input-card {
    background: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 12px;
    padding: 1.2rem;
}
.input-card label {
    color: #cdd6f4;
    font-weight: 600;
    font-size: 0.9rem;
    margin-bottom: 0.5rem;
}

/* Status bar */
.status-bar {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.6rem 1rem;
    border-radius: 10px;
    font-size: 0.85rem;
    font-weight: 500;
}
.status-idle    { background: #313244; color: #a6adc8; }
.status-running { background: #1e1e2e; color: #89b4fa; border: 1px solid #89b4fa; }
.status-done    { background: #1e1e2e; color: #a6e3a1; border: 1px solid #a6e3a1; }
.status-error   { background: #1e1e2e; color: #f38ba8; border: 1px solid #f38ba8; }

/* Output panels */
.output-panel {
    background: #181825;
    border: 1px solid #313244;
    border-radius: 12px;
    padding: 1rem;
    min-height: 200px;
    max-height: 500px;
    overflow-y: auto;
    color: #e6e9f0;
    font-size: 0.88rem;
    line-height: 1.6;
}
.output-panel .thinking { color: #e0e4f0; }
.output-panel .tool-call {
    background: #1e1e2e;
    border-left: 3px solid #89b4fa;
    padding: 0.5rem 0.8rem;
    margin: 0.6rem 0;
    border-radius: 0 8px 8px 0;
    color: #f5f5fa;
}
.output-panel .tool-call strong { color: #89b4fa; }
.output-panel .tool-call code { color: #fab387; }
.output-panel .tool-result {
    color: #a6e3a1;
    font-family: 'JetBrains Mono', 'Cascadia Code', monospace;
    font-size: 0.8rem;
    padding: 0.3rem 0.8rem;
}

/* Result panel */
.result-panel {
    background: #1c1c2c;
    border: 1px solid #a6e3a1;
    border-radius: 12px;
    padding: 1.2rem;
    color: #ffffff;
    line-height: 1.8;
    min-height: 120px;
    font-size: 0.92rem;
    box-shadow: 0 0 20px rgba(166, 227, 161, 0.08);
}
.result-panel h1, .result-panel h2 { color: #ffffff !important; font-size: 1.3rem; border-bottom: 1px solid #313244; padding-bottom: 0.4rem; }
.result-panel h3 { color: #a6e3a1 !important; font-size: 1.1rem; }
.result-panel h4 { color: #89b4fa !important; }
.result-panel strong { color: #fab387; font-weight: 700; }
.result-panel em { color: #cba6f7; }
.result-panel code { color: #f9e2af; background: #313244; padding: 2px 6px; border-radius: 4px; font-weight: 600; }
.result-panel pre { color: #ffffff; background: #11111b; padding: 1rem; border-radius: 8px; border: 1px solid #313244; }
.result-panel p { color: #f0f0ff; margin: 0.6rem 0; }
.result-panel ul, .result-panel ol { color: #f0f0ff; }
.result-panel li { margin: 0.3rem 0; }
.result-panel li::marker { color: #89b4fa; }
.result-panel blockquote { border-left: 3px solid #cba6f7; padding-left: 1rem; color: #d4d8f0; margin: 0.6rem 0; }
.result-panel a { color: #89b4fa; }

/* Buttons */
.primary-btn {
    background: linear-gradient(135deg, #667eea, #764ba2) !important;
    border: none !important;
    color: white !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    transition: all 0.2s;
}
.primary-btn:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(102,126,234,0.4); }

/* Footer */
footer { display: none !important; }
"""


# ── Agent Runner ──────────────────────────────────────────────
async def run_agent_stream(prompt: str, max_iterations: int = 15):
    task_id = str(uuid.uuid4())[:8]
    sandbox = LocalSandbox()
    registry = ToolRegistry()
    for tc in BUILTIN_TOOLS:
        registry.register(tc())
    orchestrator = AgentOrchestrator(registry, sandbox)

    thinking_parts = []
    tool_parts = []
    result = ""

    status_html = f"""<div class="status-bar status-running">
        <span>⚡ 执行中</span><span style="margin-left:auto">ID: {task_id}</span>
    </div>"""

    try:
        async for event in orchestrator.run_stream(task_id=task_id, prompt=prompt, max_iterations=max_iterations):
            kind = event.get("type")

            if kind == "thinking":
                delta = event.get("delta", "")
                thinking_parts.append(delta)
                thinking_html = _build_thinking(thinking_parts)
                tools_html = _build_tools(tool_parts)
                yield status_html, thinking_html, tools_html, ""

            elif kind == "tool_call":
                tool_name = event.get("tool", "?")
                inp = event.get("input", {})
                cmd = str(inp.get("cmd", inp))[:120]
                tool_parts.append(("tool_start", tool_name, cmd))
                thinking_html = _build_thinking(thinking_parts)
                tools_html = _build_tools(tool_parts)
                yield status_html, thinking_html, tools_html, ""

            elif kind == "tool_result":
                output = str(event.get("output", ""))[:400]
                tool_parts.append(("tool_end", "", output))
                thinking_html = _build_thinking(thinking_parts)
                tools_html = _build_tools(tool_parts)
                yield status_html, thinking_html, tools_html, ""

            elif kind == "run_completed":
                status_html = f"""<div class="status-bar status-done">
                    <span>✅ 执行完成</span><span style="margin-left:auto">ID: {task_id}</span>
                </div>"""
                yield status_html, thinking_html, tools_html, ""

        # Get final result from checkpointer
        state = orchestrator.graph.get_state({"configurable": {"thread_id": task_id}})
        if state and state.values:
            messages = state.values.get("messages", [])
            for msg in reversed(messages):
                content = getattr(msg, "content", None) or ""
                has_tools = getattr(msg, "tool_calls", None) or getattr(msg, "additional_kwargs", {}).get("tool_calls")
                if content and not has_tools:
                    result = content
                    break
        if not result and thinking_parts:
            result = "\n".join(thinking_parts[-3:])

        result_html = _build_result(result)
        yield status_html, thinking_html, tools_html, result_html

    except Exception as e:
        status_html = f"""<div class="status-bar status-error">
            <span>❌ 执行失败</span>
        </div>"""
        result_html = f"""<div class="result-panel" style="border-color:#f38ba8;">
            <h3 style="color:#f38ba8;">错误</h3>
            <pre style="color:#f38ba8;white-space:pre-wrap;">{e}</pre>
        </div>"""
        yield status_html, thinking_html, tools_html, result_html

    finally:
        await sandbox.destroy(task_id)


def _build_thinking(parts):
    if not parts:
        return '<div class="output-panel"><span style="color:#6c7086;">等待 Agent 开始思考...</span></div>'
    text = "".join(parts)
    # Clean up for HTML
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    return f'<div class="output-panel"><div class="thinking">{text}</div></div>'


def _build_tools(parts):
    if not parts:
        return '<div class="output-panel"><span style="color:#6c7086;">等待工具调用...</span></div>'
    html = '<div class="output-panel">'
    for ptype, name, content in parts:
        if ptype == "tool_start":
            html += f'<div class="tool-call"><strong>🔧 {name}</strong><br><code>{content}</code></div>'
        elif ptype == "tool_end":
            clean = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
            html += f'<div class="tool-result">→ {clean}</div>'
    html += '</div>'
    return html


def _build_result(text):
    if not text:
        return ""
    # Escape HTML
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Convert markdown-like formatting to HTML
    # Bold
    import re
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    # Inline code
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    # Code blocks
    text = re.sub(r'```(\w*)\n?(.*?)```', r'<pre>\2</pre>', text, flags=re.DOTALL)
    # Headings
    text = re.sub(r'(?m)^### (.+)', r'<h4>\1</h4>', text)
    text = re.sub(r'(?m)^## (.+)', r'<h3>\1</h3>', text)
    # Paragraphs
    paragraphs = text.split('\n\n')
    formatted = ''.join(f'<p>{p.replace(chr(10), "<br>")}</p>' for p in paragraphs if p.strip())
    return f'<div class="result-panel"><h3 style="color:#a6e3a1;margin-top:0;">📊 执行结果</h3>{formatted}</div>'


# ── UI Layout ─────────────────────────────────────────────────
def build_ui():
    with gr.Blocks(title="Cloud Agent Platform") as ui:

        # ── Header ──
        gr.HTML("""
        <div class="main-header">
            <h1>☁️ Cloud Agent Platform</h1>
            <p>提交自然语言任务 · AI Agent 自动执行 · 实时查看过程 · 获取完整结果</p>
        </div>
        """)

        # ── Input Row ──
        with gr.Row(equal_height=True):
            with gr.Column(scale=7):
                prompt = gr.Textbox(
                    label="",
                    placeholder="描述你的任务，例如：读取 https://github.com/user/repo，找出所有 TODO 并生成报告",
                    lines=2,
                    show_label=False,
                    elem_classes=["input-card"],
                )
            with gr.Column(scale=2, min_width=140):
                max_iter = gr.Slider(5, 40, value=15, step=1, label="最大轮次", info="复杂任务建议 20+")
            with gr.Column(scale=1, min_width=80):
                submit_btn = gr.Button("▶ 提交", variant="primary", elem_classes=["primary-btn"])

        # ── Status Bar ──
        status_box = gr.HTML(value='<div class="status-bar status-idle">⏳ 等待提交任务...</div>')

        # ── Main Content ──
        with gr.Row(equal_height=True):
            with gr.Column(scale=1):
                gr.Markdown("#### 🧠 思考过程")
                thinking_box = gr.HTML(value='<div class="output-panel"><span style="color:#6c7086;">Agent 推理过程将在此实时显示...</span></div>')

            with gr.Column(scale=1):
                gr.Markdown("#### 🔧 工具调用")
                tools_box = gr.HTML(value='<div class="output-panel"><span style="color:#6c7086;">工具执行记录将在此实时显示...</span></div>')

        # ── Result ──
        gr.Markdown("#### 📊 执行结果")
        result_box = gr.HTML(value='<div class="result-panel"><span style="color:#6c7086;">任务完成后结果将显示在此...</span></div>')

        # ── Examples ──
        gr.Markdown("#### 💡 试试这些示例")
        with gr.Row():
            ex1 = gr.Button("📋 搜索 TODO", size="sm", variant="secondary")
            ex2 = gr.Button("🔍 代码分析", size="sm", variant="secondary")
            ex3 = gr.Button("📝 文件操作", size="sm", variant="secondary")
            ex4 = gr.Button("🐍 Python 脚本", size="sm", variant="secondary")

        # ── Event Bindings ──
        submit_btn.click(
            fn=run_agent_stream,
            inputs=[prompt, max_iter],
            outputs=[status_box, thinking_box, tools_box, result_box],
        )

        ex1.click(fn=lambda: ("读取 https://github.com/LiuSiPeng2002/AI-ops ，克隆仓库，搜索所有 TODO/FIXME/HACK 注释，生成包含文件路径和行号的详细报告", 25),
                  outputs=[prompt, max_iter]).then(fn=run_agent_stream, inputs=[prompt, max_iter], outputs=[status_box, thinking_box, tools_box, result_box])

        ex2.click(fn=lambda: ("用 bash_exec 执行 git clone https://github.com/LiuSiPeng2002/AI-ops /workspace/repo，然后用 grep 分析代码结构，列出所有 Python 文件和它们的用途", 20),
                  outputs=[prompt, max_iter]).then(fn=run_agent_stream, inputs=[prompt, max_iter], outputs=[status_box, thinking_box, tools_box, result_box])

        ex3.click(fn=lambda: ("创建文件 /workspace/hello.py，写入一个打印 'Hello Cloud Agent Platform' 的 Python 脚本，然后运行验证", 8),
                  outputs=[prompt, max_iter]).then(fn=run_agent_stream, inputs=[prompt, max_iter], outputs=[status_box, thinking_box, tools_box, result_box])

        ex4.click(fn=lambda: ("写一个 Python 脚本计算斐波那契数列前 30 项，保存为 /workspace/fib.py 并运行，输出结果到 /workspace/fib_result.txt", 10),
                  outputs=[prompt, max_iter]).then(fn=run_agent_stream, inputs=[prompt, max_iter], outputs=[status_box, thinking_box, tools_box, result_box])

    return ui


if __name__ == "__main__":
    app = build_ui()
    app.queue(default_concurrency_limit=3)
    HEAD_HTML = """<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">"""
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        theme=gr.themes.Soft(
            primary_hue="violet",
            secondary_hue="blue",
            neutral_hue="slate",
        ),
        css=CUSTOM_CSS,
        head=HEAD_HTML,
    )
