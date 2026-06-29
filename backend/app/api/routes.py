"""FastAPI routes serving the dashboard.

All DB access is offloaded to a thread so the async event loop (which also runs
the Slack Socket Mode connection) is never blocked.
"""

from __future__ import annotations

import asyncio
from typing import Any, Optional

from fastapi import APIRouter, Query

from app.db import repository
from app.services.metrics import build_summary

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/metrics/summary")
async def metrics_summary() -> dict[str, Any]:
    return await asyncio.to_thread(build_summary)


@router.get("/events/recent")
async def events_recent(limit: int = Query(25, ge=1, le=200)) -> dict[str, Any]:
    events = await asyncio.to_thread(repository.recent_events, limit)
    return {"events": events}


@router.get("/tasks")
async def tasks(
    limit: int = Query(50, ge=1, le=200),
    status: Optional[str] = Query(None),
) -> dict[str, Any]:
    items = await asyncio.to_thread(repository.list_tasks, limit, status)
    return {"tasks": items}
