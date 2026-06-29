"""Slack event listeners.

Listeners are thin adapters: they filter out noise/self/bot events, hand the
message to the LangGraph agent, and post the resulting suggested reply back to
the thread. All business logic lives in the agent.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import OrderedDict
from typing import Any, Optional

from app.agent.graph import run_agent
from app.config import get_settings

log = logging.getLogger("slackops.listeners")

_MENTION_RE = re.compile(r"<@[A-Z0-9]+>")

# Dedup cache: a message that both mentions the bot and lands in a watched
# channel fires BOTH `app_mention` and `message` events. Process each ts once.
_recent: "OrderedDict[str, float]" = OrderedDict()
_recent_lock = asyncio.Lock()
_DEDUP_TTL_SECONDS = 60.0


async def _already_processed(key: str) -> bool:
    async with _recent_lock:
        now = time.monotonic()
        for k in list(_recent.keys()):
            if now - _recent[k] > _DEDUP_TTL_SECONDS:
                _recent.pop(k, None)
            else:
                break
        if key in _recent:
            return True
        _recent[key] = now
        return False


def _clean_text(text: str) -> str:
    return _MENTION_RE.sub("", text or "").strip()


def register_listeners(app) -> None:
    @app.event("app_mention")
    async def handle_app_mention(event: dict[str, Any], client) -> None:
        await _process(event, client)

    @app.event("message")
    async def handle_message(event: dict[str, Any], client) -> None:
        # Ignore edits, deletions, joins, bot messages, file shares, etc.
        if event.get("subtype"):
            return
        await _process(event, client)


async def _process(event: dict[str, Any], client) -> None:
    settings = get_settings()

    # Never react to bots (including ourselves) - prevents reply loops.
    if event.get("bot_id") or event.get("subtype") == "bot_message":
        return

    channel = event.get("channel")
    ts = event.get("ts")
    user = event.get("user")
    text = _clean_text(event.get("text", ""))

    if not channel or not text:
        return

    allowed = settings.allowed_channels
    if allowed and channel not in allowed:
        return

    if ts and await _already_processed(f"{channel}:{ts}"):
        return

    log.info("Processing message in %s from %s", channel, user)

    try:
        state = await run_agent(text=text, channel=channel, user=user, ts=ts)
    except Exception as exc:  # noqa: BLE001 - run_agent already guards, belt & suspenders
        log.error("Agent invocation error: %s", exc, exc_info=True)
        return

    if not state.get("should_reply") or not state.get("draft"):
        return

    thread_ts = event.get("thread_ts") or ts
    blocks = _build_blocks(state)
    try:
        await client.chat_postMessage(
            channel=channel,
            thread_ts=thread_ts,
            text=state["draft"],  # fallback for notifications/accessibility
            blocks=blocks,
        )
    except Exception as exc:  # noqa: BLE001
        log.error("Failed to post reply: %s", exc, exc_info=True)


def _build_blocks(state: dict[str, Any]) -> list[dict[str, Any]]:
    category = state.get("category", "message")
    priority = state.get("priority", "low")
    draft = state.get("draft", "")
    actions = state.get("actions", []) or []

    blocks: list[dict[str, Any]] = [
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f":robot_face: *SlackOps suggestion* · `{category}` · priority `{priority}`",
                }
            ],
        },
        {"type": "section", "text": {"type": "mrkdwn", "text": draft}},
    ]

    if actions:
        lines = []
        for a in actions:
            title = a.get("title", "item")
            url = a.get("url")
            label = "Task" if a.get("tool") == "task" else "Follow-up"
            if url:
                lines.append(f"• {label} created: <{url}|{title}>")
            else:
                lines.append(f"• {label} created: {title}")
        blocks.append(
            {"type": "section", "text": {"type": "mrkdwn", "text": "\n".join(lines)}}
        )

    blocks.append(
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "_AI-generated suggestion — review before sending._",
                }
            ],
        }
    )
    return blocks
