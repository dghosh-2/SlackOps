"""Metrics aggregation for the dashboard.

The headline number is the estimated reduction in manual triage time:

    reduction% = total_minutes_saved / (events * baseline_triage_minutes) * 100

capped at 100. The assumptions (minutes per draft/task, baseline) are configurable
in ``.env`` so the figure is transparent and defensible.
"""

from __future__ import annotations

from typing import Any

from app.config import get_settings
from app.db import repository


def build_summary() -> dict[str, Any]:
    settings = get_settings()
    totals = repository.get_totals()
    categories = repository.category_breakdown()
    timeseries = repository.events_by_day(days=14)

    events = totals["total_events"]
    minutes_saved = totals["minutes_saved"]
    baseline_total = events * settings.baseline_triage_minutes

    reduction_pct = 0.0
    if baseline_total > 0:
        reduction_pct = min(100.0, (minutes_saved / baseline_total) * 100.0)

    return {
        "totals": {
            "messages_triaged": events,
            "drafts": totals["drafts"],
            "tasks": totals["tasks"],
            "actionable": totals["actionable"],
            "minutes_saved": round(minutes_saved, 1),
            "hours_saved": round(minutes_saved / 60.0, 1),
            "avg_latency_ms": totals["avg_latency_ms"],
            "distinct_users": totals["distinct_users"],
            "distinct_channels": totals["distinct_channels"],
        },
        "triage_reduction_pct": round(reduction_pct, 1),
        "assumptions": {
            "minutes_per_draft": settings.time_saved_minutes_per_draft,
            "minutes_per_task": settings.time_saved_minutes_per_task,
            "baseline_triage_minutes": settings.baseline_triage_minutes,
        },
        "categories": categories,
        "timeseries": timeseries,
    }
