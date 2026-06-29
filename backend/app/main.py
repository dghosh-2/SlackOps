"""FastAPI application entrypoint.

A single process serves the metrics API and, inside the FastAPI lifespan, runs
the Slack Socket Mode connection as a background task (one event loop for both).
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.config import ConfigError, get_settings
from app.db.session import init_db
from app.logging_config import configure_logging

configure_logging()
log = logging.getLogger("slackops.main")


async def _run_socket_mode(app: FastAPI) -> None:
    """Background task: keep the Slack Socket Mode connection alive.

    Runtime/connection errors are logged but do not crash the API server, so the
    dashboard stays available even if Slack is misconfigured.
    """
    try:
        from app.slack.app import create_socket_mode_handler

        handler = create_socket_mode_handler()
        app.state.slack_handler = handler
        log.info("Starting Slack Socket Mode connection...")
        await handler.start_async()
    except asyncio.CancelledError:  # graceful shutdown
        raise
    except Exception as exc:  # noqa: BLE001
        log.error("Slack Socket Mode connection failed: %s", exc, exc_info=True)
        log.error("The API/dashboard will keep running. Fix Slack config and restart.")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        get_settings()  # fail fast with a readable message if config is missing
    except ConfigError as exc:
        log.error(str(exc))
        raise

    init_db()
    log.info("Database initialized.")

    slack_task = asyncio.create_task(_run_socket_mode(app), name="slack-socket-mode")
    app.state.slack_task = slack_task

    try:
        yield
    finally:
        handler = getattr(app.state, "slack_handler", None)
        if handler is not None:
            try:
                await handler.close_async()
            except Exception:  # noqa: BLE001
                pass
        slack_task.cancel()
        try:
            await slack_task
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass
        log.info("Shutdown complete.")


app = FastAPI(title="SlackOps Agent", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "slackops-agent", "status": "ok"}
