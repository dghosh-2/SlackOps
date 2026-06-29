"""FAISS-backed retriever.

The vector store is loaded lazily and cached. If the index has not been built
yet (``npm run ingest``), retrieval returns an empty list and the agent simply
proceeds without grounded context (it logs a warning).
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.config import get_settings

log = logging.getLogger("slackops.rag")

_vectorstore: Optional[Any] = None
_load_attempted = False


def _index_exists() -> bool:
    faiss_dir = get_settings().faiss_dir
    return (faiss_dir / "index.faiss").exists() and (faiss_dir / "index.pkl").exists()


def _get_vectorstore() -> Optional[Any]:
    """Load (and cache) the FAISS vector store, or None if unavailable."""
    global _vectorstore, _load_attempted
    if _vectorstore is not None:
        return _vectorstore
    if _load_attempted:
        return _vectorstore

    _load_attempted = True
    settings = get_settings()
    if not _index_exists():
        log.warning(
            "FAISS index not found at %s. Run `npm run ingest` to build it. "
            "The agent will answer without retrieved context until then.",
            settings.faiss_dir,
        )
        return None

    try:
        from langchain_community.vectorstores import FAISS
        from langchain_openai import OpenAIEmbeddings

        embeddings = OpenAIEmbeddings(
            model=settings.embedding_model, api_key=settings.openai_api_key
        )
        _vectorstore = FAISS.load_local(
            str(settings.faiss_dir),
            embeddings,
            allow_dangerous_deserialization=True,
        )
        log.info("Loaded FAISS index from %s", settings.faiss_dir)
    except Exception as exc:  # noqa: BLE001
        log.error("Failed to load FAISS index: %s", exc, exc_info=True)
        _vectorstore = None
    return _vectorstore


async def retrieve(query: str, k: Optional[int] = None) -> list[dict[str, Any]]:
    """Return up to ``k`` relevant chunks above the score threshold.

    Each item: ``{"text": str, "source": str, "score": float}``.
    """
    settings = get_settings()
    top_k = k or settings.rag_top_k
    store = _get_vectorstore()
    if store is None:
        return []

    try:
        results = await store.asimilarity_search_with_relevance_scores(query, k=top_k)
    except Exception as exc:  # noqa: BLE001
        log.error("Retrieval failed: %s", exc, exc_info=True)
        return []

    docs: list[dict[str, Any]] = []
    for doc, score in results:
        if score is None or score < settings.rag_score_threshold:
            continue
        docs.append(
            {
                "text": doc.page_content,
                "source": doc.metadata.get("source", "knowledge"),
                "score": round(float(score), 3),
            }
        )
    return docs


def format_context(docs: list[dict[str, Any]]) -> str:
    """Render retrieved chunks into a prompt-friendly context block."""
    if not docs:
        return "(no relevant internal documentation found)"
    blocks = []
    for i, d in enumerate(docs, 1):
        blocks.append(f"[{i}] (source: {d['source']})\n{d['text'].strip()}")
    return "\n\n".join(blocks)
