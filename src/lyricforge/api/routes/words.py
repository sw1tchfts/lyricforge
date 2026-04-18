from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...analysis import compare_artists, top_words, word_stats
from ..deps import db_session

router = APIRouter(prefix="/api", tags=["words"])


class WordRowOut(BaseModel):
    word: str
    count: int


class WordStatsOut(BaseModel):
    word: str
    total: int
    per_artist: dict[str, int]
    per_genre: dict[str, int]


class CompareOut(BaseModel):
    artist_a: str
    artist_b: str
    top_a: list[WordRowOut]
    top_b: list[WordRowOut]
    shared: list[str]
    unique_a: list[str]
    unique_b: list[str]
    jaccard: float


@router.get("/words/top", response_model=list[WordRowOut])
def get_top_words(
    artist: str | None = None,
    genre: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    min_length: int = Query(1, ge=1, le=20),
    session: Session = Depends(db_session),
) -> list[WordRowOut]:
    rows = top_words(session, artist=artist, genre=genre, limit=limit, min_length=min_length)
    return [WordRowOut(word=r.word, count=r.count) for r in rows]


@router.get("/words/{word}/stats", response_model=WordStatsOut)
def get_word_stats(word: str, session: Session = Depends(db_session)) -> WordStatsOut:
    stats = word_stats(session, word)
    return WordStatsOut(
        word=stats.word,
        total=stats.total,
        per_artist=stats.per_artist,
        per_genre=stats.per_genre,
    )


@router.get("/compare", response_model=CompareOut)
def get_compare(
    a: str,
    b: str,
    top: int = Query(100, ge=1, le=1000),
    session: Session = Depends(db_session),
) -> CompareOut:
    result = compare_artists(session, a, b, top=top)
    return CompareOut(
        artist_a=result.artist_a,
        artist_b=result.artist_b,
        top_a=[WordRowOut(word=w, count=c) for w, c in result.top_a],
        top_b=[WordRowOut(word=w, count=c) for w, c in result.top_b],
        shared=result.shared,
        unique_a=result.unique_a,
        unique_b=result.unique_b,
        jaccard=result.jaccard,
    )
