from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import Artist, ArtistGenre, Genre, Song, SongWord, Word


def compute_rhyme_key(word: str) -> str | None:
    """Return the CMUdict rhyming-part for a word, or None if out of vocabulary.

    Two words rhyme iff they share the same rhyming-part string.
    """
    try:
        import pronouncing
    except ImportError:
        return None
    phones_list = pronouncing.phones_for_word(word.lower())
    if not phones_list:
        return None
    return pronouncing.rhyming_part(phones_list[0])


@dataclass
class RhymeRow:
    word: str
    count: int


def rhymes_for_word(
    session: Session,
    word: str,
    artist: str | None = None,
    genre: str | None = None,
    limit: int = 50,
    min_count: int = 1,
) -> list[RhymeRow]:
    key = compute_rhyme_key(word)
    if key is None:
        return []

    q = (
        select(Word.text, func.sum(SongWord.count).label("total"))
        .select_from(SongWord)
        .join(Word, Word.id == SongWord.word_id)
        .join(Song, Song.id == SongWord.song_id)
        .join(Artist, Artist.id == Song.artist_id)
        .where(Word.rhyme_key == key)
        .where(Word.text != word.lower())
    )

    if artist:
        q = q.where(Artist.name == artist)
    if genre:
        q = q.join(ArtistGenre, ArtistGenre.artist_id == Artist.id).join(
            Genre, Genre.id == ArtistGenre.genre_id
        ).where(Genre.name == genre.lower())

    q = q.group_by(Word.text).having(func.sum(SongWord.count) >= min_count).order_by(
        func.sum(SongWord.count).desc()
    ).limit(limit)

    return [RhymeRow(word=row[0], count=int(row[1])) for row in session.execute(q).all()]
