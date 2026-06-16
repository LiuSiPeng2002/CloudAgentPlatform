import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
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
    tool_calls = relationship(
        "ToolCall", back_populates="agent_run", cascade="all, delete-orphan"
    )
    sandbox = relationship(
        "Sandbox", back_populates="agent_run", uselist=False, cascade="all, delete-orphan"
    )
