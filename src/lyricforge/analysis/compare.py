from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from .words import top_words


@dataclass
class CompareResult:
    artist_a: str
    artist_b: str
    top_a: list[tuple[str, int]]
    top_b: list[tuple[str, int]]
    shared: list[str]
    unique_a: list[str]
    unique_b: list[str]
    jaccard: float


def compare_artists(session: Session, artist_a: str, artist_b: str, top: int = 100) -> CompareResult:
    a_rows = top_words(session, artist=artist_a, limit=top)
    b_rows = top_words(session, artist=artist_b, limit=top)

    a_words = {r.word for r in a_rows}
    b_words = {r.word for r in b_rows}

    shared = sorted(a_words & b_words)
    only_a = sorted(a_words - b_words)
    only_b = sorted(b_words - a_words)

    union = a_words | b_words
    jaccard = len(shared) / len(union) if union else 0.0

    return CompareResult(
        artist_a=artist_a,
        artist_b=artist_b,
        top_a=[(r.word, r.count) for r in a_rows],
        top_b=[(r.word, r.count) for r in b_rows],
        shared=shared,
        unique_a=only_a,
        unique_b=only_b,
        jaccard=jaccard,
    )
