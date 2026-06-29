"""Notion integration wrapper.

Creates tasks/follow-ups and lists open follow-ups. The wrapper introspects the
target database schema once and adapts its writes to the actual property types,
so it works whether your columns are ``select`` or ``status``, ``rich_text`` or
``url`` - without the caller needing to know.

Expected (recommended) database columns:
    Name (title), Status (select|status), Priority (select), Source (rich_text|url)
Missing columns are simply skipped.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.config import get_settings

log = logging.getLogger("slackops.notion")

_DONE_VALUES = {"done", "closed", "complete", "completed", "resolved"}


class NotionError(RuntimeError):
    """Raised when a Notion API call fails."""


class NotionService:
    """Thin async wrapper around the Notion client for our task database."""

    def __init__(self) -> None:
        settings = get_settings()
        # Imported lazily so a missing dependency surfaces only when used.
        from notion_client import AsyncClient

        self._client = AsyncClient(auth=settings.notion_api_key)
        self._db_id = settings.notion_tasks_database_id
        self._schema: Optional[dict[str, str]] = None
        self._title_prop: Optional[str] = None

    async def _load_schema(self) -> dict[str, str]:
        if self._schema is not None:
            return self._schema
        try:
            db = await self._client.databases.retrieve(database_id=self._db_id)
        except Exception as exc:  # noqa: BLE001
            raise NotionError(f"Could not read Notion database: {exc}") from exc

        props = db.get("properties", {})
        self._schema = {name: meta.get("type", "") for name, meta in props.items()}
        for name, ptype in self._schema.items():
            if ptype == "title":
                self._title_prop = name
                break
        return self._schema

    def _find_prop(self, schema: dict[str, str], *candidates: str) -> Optional[str]:
        """Case-insensitive lookup of a property by candidate names."""
        lowered = {name.lower(): name for name in schema}
        for cand in candidates:
            if cand.lower() in lowered:
                return lowered[cand.lower()]
        return None

    def _build_value(self, ptype: str, value: str) -> Optional[dict[str, Any]]:
        """Build a Notion property value payload matching the column type.

        ``status`` columns are intentionally skipped on create because their
        options cannot be auto-created via the API (unlike ``select``).
        """
        if ptype == "select":
            return {"select": {"name": value}}
        if ptype == "rich_text":
            return {"rich_text": [{"text": {"content": value}}]}
        if ptype == "url":
            return {"url": value}
        if ptype == "title":
            return {"title": [{"text": {"content": value}}]}
        return None

    async def create_task(
        self,
        *,
        title: str,
        priority: str = "Medium",
        category: str = "task",
        source: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create a page in the tasks database. Returns ``{page_id, url}``."""
        schema = await self._load_schema()
        title_prop = self._title_prop
        if not title_prop:
            raise NotionError("Database has no title property; cannot create task.")

        properties: dict[str, Any] = {
            title_prop: {"title": [{"text": {"content": title[:1900]}}]}
        }

        priority_prop = self._find_prop(schema, "Priority")
        if priority_prop:
            val = self._build_value(schema[priority_prop], priority.capitalize())
            if val:
                properties[priority_prop] = val

        category_prop = self._find_prop(schema, "Category", "Type")
        if category_prop:
            val = self._build_value(schema[category_prop], category)
            if val:
                properties[category_prop] = val

        if source:
            source_prop = self._find_prop(schema, "Source", "Link", "Slack")
            if source_prop:
                val = self._build_value(schema[source_prop], source)
                if val:
                    properties[source_prop] = val

        try:
            page = await self._client.pages.create(
                parent={"database_id": self._db_id}, properties=properties
            )
        except Exception as exc:  # noqa: BLE001
            raise NotionError(f"Failed to create Notion task: {exc}") from exc

        return {"page_id": page.get("id"), "url": page.get("url")}

    async def list_open_followups(self, limit: int = 25) -> list[dict[str, Any]]:
        """Return non-completed pages from the database (best-effort)."""
        schema = await self._load_schema()
        title_prop = self._title_prop or self._find_prop(schema, "Name", "Title")
        status_prop = self._find_prop(schema, "Status", "State")
        priority_prop = self._find_prop(schema, "Priority")

        try:
            resp = await self._client.databases.query(
                database_id=self._db_id, page_size=min(limit * 2, 100)
            )
        except Exception as exc:  # noqa: BLE001
            raise NotionError(f"Failed to query Notion database: {exc}") from exc

        items: list[dict[str, Any]] = []
        for page in resp.get("results", []):
            props = page.get("properties", {})
            title = _read_title(props.get(title_prop or "", {}))
            status = _read_status(props.get(status_prop or "", {})) if status_prop else None
            priority = (
                _read_status(props.get(priority_prop or "", {})) if priority_prop else None
            )
            if status and status.lower() in _DONE_VALUES:
                continue
            items.append(
                {
                    "title": title or "(untitled)",
                    "status": status or "open",
                    "priority": priority,
                    "url": page.get("url"),
                    "id": page.get("id"),
                }
            )
            if len(items) >= limit:
                break
        return items


def _read_title(prop: dict[str, Any]) -> Optional[str]:
    arr = prop.get("title") or []
    return "".join(part.get("plain_text", "") for part in arr) or None


def _read_status(prop: dict[str, Any]) -> Optional[str]:
    """Read a select/status property's display value."""
    if not prop:
        return None
    ptype = prop.get("type")
    if ptype == "select" and prop.get("select"):
        return prop["select"].get("name")
    if ptype == "status" and prop.get("status"):
        return prop["status"].get("name")
    return None


_service: Optional[NotionService] = None


def get_notion_service() -> NotionService:
    """Cached singleton accessor."""
    global _service
    if _service is None:
        _service = NotionService()
    return _service
