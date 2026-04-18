from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import Artist, ArtistGenre, Genre, Song, SongWord, Word


@dataclass
class WordRow:
    word: str
    count: int


def top_words(
    session: Session,
    artist: str | None = None,
    genre: str | None = None,
    limit: int = 50,
    min_length: int = 1,
    exclude: set[str] | None = None,
) -> list[WordRow]:
    q = (
        select(Word.text, func.sum(SongWord.count).label("total"))
        .select_from(SongWord)
        .join(Word, Word.id == SongWord.word_id)
        .join(Song, Song.id == SongWord.song_id)
        .join(Artist, Artist.id == Song.artist_id)
    )

    if artist:
        q = q.where(Artist.name == artist)
    if genre:
        q = q.join(ArtistGenre, ArtistGenre.artist_id == Artist.id).join(
            Genre, Genre.id == ArtistGenre.genre_id
        ).where(Genre.name == genre.lower())
    if min_length > 1:
        q = q.where(func.length(Word.text) >= min_length)
    if exclude:
        q = q.where(Word.text.notin_(exclude))

    q = q.group_by(Word.text).order_by(func.sum(SongWord.count).desc()).limit(limit)

    return [WordRow(word=row[0], count=int(row[1])) for row in session.execute(q).all()]
