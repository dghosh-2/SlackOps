"""Builds the Slack Bolt AsyncApp and the Socket Mode handler."""

from __future__ import annotations

import logging

from app.config import get_settings

log = logging.getLogger("slackops.slack")


def build_app():
    """Construct an AsyncApp with listeners registered."""
    from slack_bolt.async_app import AsyncApp

    settings = get_settings()
    app = AsyncApp(
        token=settings.slack_bot_token,
        signing_secret=settings.slack_signing_secret,
    )

    from app.slack.listeners import register_listeners

    register_listeners(app)
    return app


def create_socket_mode_handler():
    """Construct the Socket Mode handler (requires SLACK_APP_TOKEN, xapp-...)."""
    from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler

    settings = get_settings()
    app = build_app()
    return AsyncSocketModeHandler(app, settings.slack_app_token)
