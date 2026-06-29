"""Typed state passed between LangGraph nodes."""

from __future__ import annotations

from typing import Any, Optional, TypedDict

from pydantic import BaseModel, Field

Category = str  # one of: question | request | task | fyi | noise
Priority = str  # one of: low | medium | high


class Triage(BaseModel):
    """Structured triage output produced by the triage node."""

    category: str = Field(
        description="One of: question, request, task, fyi, noise.",
    )
    priority: str = Field(
        description="One of: low, medium, high.",
    )
    needs_action: bool = Field(
        description="True if the message requires a follow-up action or task.",
    )
    reason: str = Field(
        description="One short sentence explaining the classification.",
    )


class AgentState(TypedDict, total=False):
    # --- inputs ---
    text: str
    channel: str
    user: Optional[str]
    ts: Optional[str]
    started_at: float

    # --- triage ---
    category: Category
    priority: Priority
    needs_action: bool
    triage_reason: str

    # --- retrieval ---
    retrieved: list[dict[str, Any]]
    context: str
    retrieved_count: int

    # --- act ---
    actions: list[dict[str, Any]]
    task_created: bool

    # --- draft ---
    draft: Optional[str]
    should_reply: bool

    # --- bookkeeping ---
    latency_ms: int
    minutes_saved: float
    error: Optional[str]
