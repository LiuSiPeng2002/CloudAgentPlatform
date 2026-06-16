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
