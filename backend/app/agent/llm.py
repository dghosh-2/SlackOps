"""LLM factory. The only place ChatOpenAI is constructed."""

from __future__ import annotations

from app.config import get_settings


def get_chat_llm(temperature: float = 0.2):
    """Return a configured ChatOpenAI instance."""
    from langchain_openai import ChatOpenAI

    settings = get_settings()
    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=temperature,
        timeout=30,
        max_retries=2,
    )
