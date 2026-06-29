"""LangGraph node implementations."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agent import prompts, tools
from app.agent.llm import get_chat_llm
from app.agent.state import AgentState, Triage
from app.config import get_settings
from app.db import repository
from app.rag.retriever import format_context, retrieve

log = logging.getLogger("slackops.agent")

_VALID_CATEGORIES = {"question", "request", "task", "fyi", "noise"}
_VALID_PRIORITIES = {"low", "medium", "high"}


async def triage_node(state: AgentState) -> dict[str, Any]:
    llm = get_chat_llm(temperature=0)
    classifier = llm.with_structured_output(Triage)
    try:
        result: Triage = await classifier.ainvoke(
            [
                SystemMessage(content=prompts.TRIAGE_SYSTEM),
                HumanMessage(content=state["text"]),
            ]
        )
        category = result.category.strip().lower()
        priority = result.priority.strip().lower()
    except Exception as exc:  # noqa: BLE001
        log.error("Triage failed, defaulting to question: %s", exc)
        return {
            "category": "question",
            "priority": "low",
            "needs_action": False,
            "triage_reason": "triage error fallback",
        }

    if category not in _VALID_CATEGORIES:
        category = "question"
    if priority not in _VALID_PRIORITIES:
        priority = "low"

    log.info("Triage: category=%s priority=%s action=%s", category, priority, result.needs_action)
    return {
        "category": category,
        "priority": priority,
        "needs_action": bool(result.needs_action),
        "triage_reason": result.reason,
    }


async def retrieve_node(state: AgentState) -> dict[str, Any]:
    docs = await retrieve(state["text"])
    return {
        "retrieved": docs,
        "context": format_context(docs),
        "retrieved_count": len(docs),
    }


async def act_node(state: AgentState) -> dict[str, Any]:
    category = state.get("category", "")
    if not state.get("needs_action") or category not in {"task", "request"}:
        return {"actions": [], "task_created": False}

    llm = get_chat_llm(temperature=0)
    llm_with_tools = llm.bind_tools(tools.ACT_TOOLS)

    context = state.get("context", "")
    human = (
        f"Slack message:\n{state['text']}\n\n"
        f"Internal context:\n{context}\n\n"
        "Decide whether to create a task or follow-up. Only call a tool if there "
        "is a concrete action item."
    )

    src_token = tools.source_ctx.set(
        {
            "channel": state.get("channel"),
            "user": state.get("user"),
            "link": _slack_link(state),
        }
    )
    actions: list[dict[str, Any]] = []
    act_token = tools.actions_ctx.set(actions)
    try:
        response = await llm_with_tools.ainvoke(
            [
                SystemMessage(content=prompts.ACT_SYSTEM),
                HumanMessage(content=human),
            ]
        )
        for call in getattr(response, "tool_calls", []) or []:
            tool_obj = tools.ACT_TOOLS_BY_NAME.get(call.get("name", ""))
            if tool_obj is None:
                continue
            try:
                await tool_obj.ainvoke(call.get("args", {}))
            except Exception as exc:  # noqa: BLE001
                log.error("Tool %s failed: %s", call.get("name"), exc)
    except Exception as exc:  # noqa: BLE001
        log.error("Act node failed: %s", exc, exc_info=True)
    finally:
        tools.actions_ctx.reset(act_token)
        tools.source_ctx.reset(src_token)

    return {"actions": actions, "task_created": len(actions) > 0}


async def draft_node(state: AgentState) -> dict[str, Any]:
    llm = get_chat_llm(temperature=0.3)
    actions = state.get("actions", [])
    actions_summary = (
        "; ".join(f"{a['tool']}: {a['title']}" for a in actions) if actions else "none"
    )
    human = (
        f"Category: {state.get('category')}\n\n"
        f"Message from a teammate:\n{state['text']}\n\n"
        f"Internal context:\n{state.get('context', '')}\n\n"
        f"Actions taken: {actions_summary}\n\n"
        "Write the suggested reply body."
    )
    try:
        response = await llm.ainvoke(
            [
                SystemMessage(content=prompts.DRAFT_SYSTEM),
                HumanMessage(content=human),
            ]
        )
        draft = (response.content or "").strip()
    except Exception as exc:  # noqa: BLE001
        log.error("Draft node failed: %s", exc, exc_info=True)
        return {"draft": None, "should_reply": False}

    return {"draft": draft or None, "should_reply": bool(draft)}


async def log_node(state: AgentState) -> dict[str, Any]:
    settings = get_settings()
    started = state.get("started_at")
    latency_ms = int((time.monotonic() - started) * 1000) if started else 0

    minutes = 0.0
    if state.get("should_reply") and state.get("draft"):
        minutes += settings.time_saved_minutes_per_draft
    if state.get("task_created"):
        minutes += settings.time_saved_minutes_per_task

    await asyncio.to_thread(
        repository.log_event,
        slack_channel=state.get("channel", "unknown"),
        slack_user=state.get("user"),
        slack_ts=state.get("ts"),
        category=state.get("category", "unknown"),
        priority=state.get("priority", "low"),
        needs_action=bool(state.get("needs_action")),
        drafted=bool(state.get("should_reply") and state.get("draft")),
        task_created=bool(state.get("task_created")),
        retrieved_count=int(state.get("retrieved_count", 0)),
        latency_ms=latency_ms,
        minutes_saved=minutes,
        summary=state.get("triage_reason"),
        error=state.get("error"),
    )
    return {"latency_ms": latency_ms, "minutes_saved": minutes}


def _slack_link(state: AgentState) -> str:
    channel = state.get("channel")
    ts = state.get("ts")
    if channel and ts:
        return f"slack://channel?id={channel}&message={ts}"
    return f"slack:{channel or 'unknown'}"
