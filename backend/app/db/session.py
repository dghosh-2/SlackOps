"""Engine + session management (synchronous SQLAlchemy).

Async callers (Slack handlers, FastAPI routes) should wrap repository calls in
``asyncio.to_thread`` to avoid blocking the event loop; SQLite operations are
fast and short, so this keeps the design simple and robust.

Engine creation is lazy so that merely importing this module does not require a
valid configuration (config is validated explicitly at startup).
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, Optional, Tuple

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db.models import Base

_engine: Optional[Engine] = None
_SessionFactory: Optional[sessionmaker] = None


def _ensure_engine() -> Tuple[Engine, sessionmaker]:
    global _engine, _SessionFactory
    if _engine is None or _SessionFactory is None:
        settings = get_settings()
        settings.ensure_dirs()
        _engine = create_engine(
            settings.sync_database_url,
            connect_args={"check_same_thread": False},
            future=True,
        )
        _SessionFactory = sessionmaker(
            bind=_engine, autoflush=False, expire_on_commit=False
        )
    return _engine, _SessionFactory


def init_db() -> None:
    """Create tables if they do not exist."""
    engine, _ = _ensure_engine()
    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session scope. Commits on success, rolls back on error."""
    _, factory = _ensure_engine()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
