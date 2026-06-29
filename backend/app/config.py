"""Centralized configuration with fail-fast validation.

All environment access funnels through :func:`get_settings`. Nothing else in the
codebase should read ``os.environ`` directly. Required credentials have no
defaults, so a missing key raises a clear, actionable error on startup (there is
intentionally no mock/offline mode).
"""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

# --- Resolved paths ---------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
ROOT_DIR = BACKEND_DIR.parent
ENV_FILE = ROOT_DIR / ".env"


class Settings(BaseSettings):
    """Strongly-typed application settings, loaded from the repo-root ``.env``."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- OpenAI (LLM + embeddings) ---
    openai_api_key: str
    openai_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"

    # --- Slack (Socket Mode) ---
    slack_bot_token: str
    slack_app_token: str
    slack_signing_secret: str
    slack_allowed_channels: str = ""

    # --- Notion ---
    notion_api_key: str
    notion_tasks_database_id: str

    # --- Tunables (time-saved heuristics + RAG) ---
    time_saved_minutes_per_draft: float = 4.0
    time_saved_minutes_per_task: float = 6.0
    baseline_triage_minutes: float = 5.0
    rag_top_k: int = 4
    rag_score_threshold: float = 0.2

    # --- Server ---
    api_port: int = 8000

    # --- Derived helpers ----------------------------------------------------
    @property
    def allowed_channels(self) -> list[str]:
        """Channel IDs the bot is restricted to (empty list = all channels)."""
        return [c.strip() for c in self.slack_allowed_channels.split(",") if c.strip()]

    @property
    def data_dir(self) -> Path:
        return BACKEND_DIR / "data"

    @property
    def faiss_dir(self) -> Path:
        return self.data_dir / "faiss"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "slackops.db"

    @property
    def sync_database_url(self) -> str:
        return f"sqlite:///{self.db_path}"

    @property
    def knowledge_dir(self) -> Path:
        return APP_DIR / "knowledge"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.faiss_dir.mkdir(parents=True, exist_ok=True)


# Required fields and the env var the user must set, for friendly errors.
_REQUIRED_FIELDS = {
    "openai_api_key": "OPENAI_API_KEY",
    "slack_bot_token": "SLACK_BOT_TOKEN",
    "slack_app_token": "SLACK_APP_TOKEN",
    "slack_signing_secret": "SLACK_SIGNING_SECRET",
    "notion_api_key": "NOTION_API_KEY",
    "notion_tasks_database_id": "NOTION_TASKS_DATABASE_ID",
}


class ConfigError(RuntimeError):
    """Raised when configuration is invalid or incomplete."""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings, or raise a readable :class:`ConfigError`."""
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError as exc:
        missing = _collect_missing(exc)
        lines = ["", "SlackOps configuration error.", ""]
        if missing:
            lines.append("Missing required environment variables:")
            lines.extend(f"  - {name}" for name in missing)
            lines.append("")
            lines.append(f"Copy .env.example to .env (at {ROOT_DIR}) and fill them in.")
        else:
            lines.append(str(exc))
        raise ConfigError("\n".join(lines)) from exc


def _collect_missing(exc: ValidationError) -> list[str]:
    missing: list[str] = []
    for err in exc.errors():
        if err.get("type") == "missing" and err.get("loc"):
            field = str(err["loc"][0])
            missing.append(_REQUIRED_FIELDS.get(field, field.upper()))
    return missing


def load_settings_or_exit() -> Settings:
    """Load settings, printing a clean message and exiting on failure.

    Used by CLI entrypoints (e.g. the ingest script) where a traceback is noise.
    """
    try:
        return get_settings()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
