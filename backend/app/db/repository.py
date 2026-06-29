"""Repository: the only place that reads/writes the database.

Functions return plain dicts/primitives so callers (FastAPI, metrics service)
never touch detached ORM instances.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import func, select

from app.db.models import Event, Task
from app.db.session import session_scope


# --- Serialization helpers --------------------------------------------------
def _event_to_dict(e: Event) -> dict[str, Any]:
    return {
        "id": e.id,
        "created_at": e.created_at.isoformat() if e.created_at else None,
        "channel": e.slack_channel,
        "user": e.slack_user,
        "ts": e.slack_ts,
        "category": e.category,
        "priority": e.priority,
        "needs_action": e.needs_action,
        "drafted": e.drafted,
        "task_created": e.task_created,
        "retrieved_count": e.retrieved_count,
        "latency_ms": e.latency_ms,
        "minutes_saved": round(e.minutes_saved, 2),
        "summary": e.summary,
        "error": e.error,
    }


def _task_to_dict(t: Task) -> dict[str, Any]:
    return {
        "id": t.id,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "title": t.title,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "source_channel": t.source_channel,
        "source_user": t.source_user,
        "notion_page_id": t.notion_page_id,
        "notion_url": t.notion_url,
    }


# --- Writes -----------------------------------------------------------------
def log_event(
    *,
    slack_channel: str,
    slack_user: Optional[str],
    slack_ts: Optional[str],
    category: str,
    priority: str,
    needs_action: bool,
    drafted: bool,
    task_created: bool,
    retrieved_count: int,
    latency_ms: int,
    minutes_saved: float,
    summary: Optional[str] = None,
    error: Optional[str] = None,
) -> dict[str, Any]:
    with session_scope() as session:
        event = Event(
            slack_channel=slack_channel,
            slack_user=slack_user,
            slack_ts=slack_ts,
            category=category,
            priority=priority,
            needs_action=needs_action,
            drafted=drafted,
            task_created=task_created,
            retrieved_count=retrieved_count,
            latency_ms=latency_ms,
            minutes_saved=minutes_saved,
            summary=summary,
            error=error,
        )
        session.add(event)
        session.flush()
        return _event_to_dict(event)


def create_task_record(
    *,
    title: str,
    category: str = "task",
    priority: str = "medium",
    status: str = "open",
    source_channel: Optional[str] = None,
    source_user: Optional[str] = None,
    notion_page_id: Optional[str] = None,
    notion_url: Optional[str] = None,
) -> dict[str, Any]:
    with session_scope() as session:
        task = Task(
            title=title,
            category=category,
            priority=priority,
            status=status,
            source_channel=source_channel,
            source_user=source_user,
            notion_page_id=notion_page_id,
            notion_url=notion_url,
        )
        session.add(task)
        session.flush()
        return _task_to_dict(task)


def update_task_status(task_id: int, status: str) -> Optional[dict[str, Any]]:
    with session_scope() as session:
        task = session.get(Task, task_id)
        if task is None:
            return None
        task.status = status
        session.flush()
        return _task_to_dict(task)


# --- Reads ------------------------------------------------------------------
def get_totals() -> dict[str, Any]:
    with session_scope() as session:
        total_events = session.scalar(select(func.count(Event.id))) or 0
        drafts = (
            session.scalar(select(func.count(Event.id)).where(Event.drafted.is_(True)))
            or 0
        )
        tasks = (
            session.scalar(
                select(func.count(Event.id)).where(Event.task_created.is_(True))
            )
            or 0
        )
        actionable = (
            session.scalar(
                select(func.count(Event.id)).where(Event.needs_action.is_(True))
            )
            or 0
        )
        minutes_saved = session.scalar(select(func.coalesce(func.sum(Event.minutes_saved), 0.0))) or 0.0
        avg_latency = session.scalar(select(func.coalesce(func.avg(Event.latency_ms), 0.0))) or 0.0
        distinct_users = (
            session.scalar(select(func.count(func.distinct(Event.slack_user)))) or 0
        )
        distinct_channels = (
            session.scalar(select(func.count(func.distinct(Event.slack_channel)))) or 0
        )
        return {
            "total_events": int(total_events),
            "drafts": int(drafts),
            "tasks": int(tasks),
            "actionable": int(actionable),
            "minutes_saved": round(float(minutes_saved), 1),
            "avg_latency_ms": int(avg_latency),
            "distinct_users": int(distinct_users),
            "distinct_channels": int(distinct_channels),
        }


def category_breakdown() -> list[dict[str, Any]]:
    with session_scope() as session:
        rows = session.execute(
            select(Event.category, func.count(Event.id)).group_by(Event.category)
        ).all()
        return [{"category": c, "count": int(n)} for c, n in rows]


def events_by_day(days: int = 14) -> list[dict[str, Any]]:
    with session_scope() as session:
        day = func.date(Event.created_at)
        rows = session.execute(
            select(
                day.label("day"),
                func.count(Event.id),
                func.coalesce(func.sum(Event.minutes_saved), 0.0),
            )
            .group_by(day)
            .order_by(day)
        ).all()
        series = [
            {"day": str(d), "count": int(n), "minutes_saved": round(float(m), 1)}
            for d, n, m in rows
        ]
        return series[-days:]


def recent_events(limit: int = 20) -> list[dict[str, Any]]:
    with session_scope() as session:
        rows = session.scalars(
            select(Event).order_by(Event.created_at.desc()).limit(limit)
        ).all()
        return [_event_to_dict(e) for e in rows]


def list_tasks(limit: int = 50, status: Optional[str] = None) -> list[dict[str, Any]]:
    with session_scope() as session:
        stmt = select(Task).order_by(Task.created_at.desc())
        if status:
            stmt = stmt.where(Task.status == status)
        rows = session.scalars(stmt.limit(limit)).all()
        return [_task_to_dict(t) for t in rows]
