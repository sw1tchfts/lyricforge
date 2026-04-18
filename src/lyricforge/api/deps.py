from __future__ import annotations

from typing import Iterator

from sqlalchemy.orm import Session

from ..db import get_session


def db_session() -> Iterator[Session]:
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
