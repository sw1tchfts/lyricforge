from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...analysis import rhymes_for_word
from ..deps import db_session

router = APIRouter(prefix="/api/rhymes", tags=["rhymes"])


class RhymeOut(BaseModel):
    word: str
    count: int


@router.get("/{word}", response_model=list[RhymeOut])
def get_rhymes(
    word: str,
    artist: str | None = None,
    genre: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    min_count: int = Query(1, ge=1),
    session: Session = Depends(db_session),
) -> list[RhymeOut]:
    rows = rhymes_for_word(
        session, word, artist=artist, genre=genre, limit=limit, min_count=min_count
    )
    return [RhymeOut(word=r.word, count=r.count) for r in rows]
