from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import Artist, ArtistGenre, Genre, Song, SongWord, Word


@dataclass
class WordStats:
    word: str
    total: int
    per_artist: dict[str, int] = field(default_factory=dict)
    per_genre: dict[str, int] = field(default_factory=dict)


def word_stats(session: Session, word: str) -> WordStats:
    lowered = word.lower()
    word_row = session.scalar(select(Word).where(Word.text == lowered))
    if word_row is None:
        return WordStats(word=lowered, total=0)

    total_q = select(func.sum(SongWord.count)).where(SongWord.word_id == word_row.id)
    total = int(session.execute(total_q).scalar() or 0)

    per_artist_q = (
        select(Artist.name, func.sum(SongWord.count))
        .join(Song, Song.artist_id == Artist.id)
        .join(SongWord, SongWord.song_id == Song.id)
        .where(SongWord.word_id == word_row.id)
        .group_by(Artist.name)
        .order_by(func.sum(SongWord.count).desc())
    )
    per_artist = {name: int(count) for name, count in session.execute(per_artist_q).all()}

    per_genre_q = (
        select(Genre.name, func.sum(SongWord.count))
        .join(ArtistGenre, ArtistGenre.genre_id == Genre.id)
        .join(Artist, Artist.id == ArtistGenre.artist_id)
        .join(Song, Song.artist_id == Artist.id)
        .join(SongWord, SongWord.song_id == Song.id)
        .where(SongWord.word_id == word_row.id)
        .group_by(Genre.name)
        .order_by(func.sum(SongWord.count).desc())
    )
    per_genre = {name: int(count) for name, count in session.execute(per_genre_q).all()}

    return WordStats(word=lowered, total=total, per_artist=per_artist, per_genre=per_genre)
