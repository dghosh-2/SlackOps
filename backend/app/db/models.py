"""SQLAlchemy ORM models for the usage log.

Two tables:
- ``events``: one row per Slack message the agent processed (the source of all
  adoption / time-saved metrics).
- ``tasks``: tasks/follow-ups the agent created (mirrors Notion pages so the
  dashboard can show them without hitting Notion).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    # Slack provenance (no message bodies are stored, only identifiers).
    slack_channel: Mapped[str] = mapped_column(String(64), index=True)
    slack_user: Mapped[str | None] = mapped_column(String(64), nullable=True)
    slack_ts: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Triage results.
    category: Mapped[str] = mapped_column(String(32), index=True)
    priority: Mapped[str] = mapped_column(String(16), default="low")
    needs_action: Mapped[bool] = mapped_column(Boolean, default=False)

    # Outcomes.
    drafted: Mapped[bool] = mapped_column(Boolean, default=False)
    task_created: Mapped[bool] = mapped_column(Boolean, default=False)
    retrieved_count: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    minutes_saved: Mapped[float] = mapped_column(Float, default=0.0)

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    title: Mapped[str] = mapped_column(String(512))
    category: Mapped[str] = mapped_column(String(32), default="task")
    priority: Mapped[str] = mapped_column(String(16), default="medium")
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)

    source_channel: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_user: Mapped[str | None] = mapped_column(String(64), nullable=True)

    notion_page_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notion_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
