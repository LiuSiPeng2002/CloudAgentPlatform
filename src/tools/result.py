from dataclasses import dataclass, field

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
            total_len = len(self.output)
            suffix = f"\n\n... (输出已截断，省略了 {total_len - MAX_OUTPUT_CHARS} 字符)"
            # Truncate content to ensure total (content + suffix) <= MAX_OUTPUT_CHARS
            self.output = self.output[:MAX_OUTPUT_CHARS - len(suffix)] + suffix
