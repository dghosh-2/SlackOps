"""LangGraph wiring and the public ``run_agent`` entrypoint.

Flow:  triage -> (retrieve -> act -> draft ->) log
``noise`` messages short-circuit straight to ``log`` (no retrieval, no reply).
"""

from __future__ import annotations

import logging
import time
from functools import lru_cache
from typing import Any, Optional

from langgraph.graph import END, StateGraph

from app.agent import nodes
from app.agent.state import AgentState
from app.db import repository

log = logging.getLogger("slackops.graph")


def _route_after_triage(state: AgentState) -> str:
    return "log" if state.get("category") == "noise" else "retrieve"


@lru_cache(maxsize=1)
def get_graph():
    """Build and cache the compiled LangGraph workflow."""
    builder = StateGraph(AgentState)
    builder.add_node("triage", nodes.triage_node)
    builder.add_node("retrieve", nodes.retrieve_node)
    builder.add_node("act", nodes.act_node)
    builder.add_node("draft", nodes.draft_node)
    builder.add_node("log", nodes.log_node)

    builder.set_entry_point("triage")
    builder.add_conditional_edges(
        "triage", _route_after_triage, {"retrieve": "retrieve", "log": "log"}
    )
    builder.add_edge("retrieve", "act")
    builder.add_edge("act", "draft")
    builder.add_edge("draft", "log")
    builder.add_edge("log", END)

    return builder.compile()


async def run_agent(
    *,
    text: str,
    channel: str,
    user: Optional[str],
    ts: Optional[str],
) -> dict[str, Any]:
    """Run the full workflow for one message. Never raises; returns final state."""
    initial: AgentState = {
        "text": text,
        "channel": channel,
        "user": user,
        "ts": ts,
        "started_at": time.monotonic(),
        "actions": [],
        "retrieved": [],
    }
    try:
        return await get_graph().ainvoke(initial)
    except Exception as exc:  # noqa: BLE001
        log.error("Agent run failed: %s", exc, exc_info=True)
        try:
            repository.log_event(
                slack_channel=channel,
                slack_user=user,
                slack_ts=ts,
                category="error",
                priority="low",
                needs_action=False,
                drafted=False,
                task_created=False,
                retrieved_count=0,
                latency_ms=0,
                minutes_saved=0.0,
                error=str(exc),
            )
        except Exception:  # noqa: BLE001
            pass
        return {"error": str(exc), "should_reply": False, "draft": None}
