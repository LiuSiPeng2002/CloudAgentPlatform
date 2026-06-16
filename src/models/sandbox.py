import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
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
