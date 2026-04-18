from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from ..config import settings
from .schema import Base

_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None


def get_engine(db_url: str | None = None) -> Engine:
    global _engine, _SessionFactory
    if _engine is None or db_url is not None:
        url = db_url or settings.db_url
        _engine = create_engine(url, future=True, connect_args={"check_same_thread": False})
        _SessionFactory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def init_db(db_url: str | None = None) -> Engine:
    engine = get_engine(db_url)
    Base.metadata.create_all(engine)
    return engine


def get_session() -> Session:
    if _SessionFactory is None:
        init_db()
    assert _SessionFactory is not None
    return _SessionFactory()


@contextmanager
def session_scope() -> Iterator[Session]:
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
