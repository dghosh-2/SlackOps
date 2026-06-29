"""Tool-calling tools for the act node.

Source attribution (which Slack channel/user triggered the action) is passed via
context variables so it doesn't pollute the tool schema the LLM sees. The node
sets these before invoking tools.
"""

from __future__ import annotations

import asyncio
import logging
from contextvars import ContextVar
from typing import Any, Optional

from langchain_core.tools import tool

from app.db import repository
from app.integrations.notion import NotionError, get_notion_service

log = logging.getLogger("slackops.tools")

# Per-invocation context populated by the act node.
source_ctx: ContextVar[dict[str, Any]] = ContextVar("source_ctx", default={})
actions_ctx: ContextVar[Optional[list[dict[str, Any]]]] = ContextVar(
    "actions_ctx", default=None
)


async def _create(title: str, priority: str, category: str) -> str:
    src = source_ctx.get()
    service = get_notion_service()
    result = await service.create_task(
        title=title,
        priority=priority,
        category=category,
        source=src.get("link"),
    )
    await asyncio.to_thread(
        repository.create_task_record,
        title=title,
        category=category,
        priority=priority,
        status="open",
        source_channel=src.get("channel"),
        source_user=src.get("user"),
        notion_page_id=result.get("page_id"),
        notion_url=result.get("url"),
    )
    actions = actions_ctx.get()
    if actions is not None:
        actions.append(
            {
                "tool": category,
                "title": title,
                "priority": priority,
                "url": result.get("url"),
            }
        )
    log.info("Created Notion %s: %s", category, title)
    return f"Created {category} '{title}'."


@tool
async def create_notion_task(title: str, priority: str = "medium") -> str:
    """Create a tracked task in Notion for a concrete, actionable work item.

    Args:
        title: Concise, imperative summary of the work to do.
        priority: One of low, medium, high.
    """
    try:
        return await _create(title, priority, "task")
    except NotionError as exc:
        log.error("create_notion_task failed: %s", exc)
        return f"Failed to create task: {exc}"


@tool
async def track_followup(title: str, priority: str = "low") -> str:
    """Register a follow-up to check back on later (lighter than a full task).

    Args:
        title: Concise summary of what to follow up on.
        priority: One of low, medium, high.
    """
    try:
        return await _create(title, priority, "followup")
    except NotionError as exc:
        log.error("track_followup failed: %s", exc)
        return f"Failed to create follow-up: {exc}"


# Tools bound to the act node's LLM.
ACT_TOOLS = [create_notion_task, track_followup]
ACT_TOOLS_BY_NAME = {t.name: t for t in ACT_TOOLS}
