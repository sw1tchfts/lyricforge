from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.rhymes import compute_rhyme_key
from ..db import Artist, ArtistGenre, Genre, GenreSource, Song, SongWord, Word
from .genius import FetchedArtist, FetchedSong, fetch_artist, fetch_song
from .normalize import word_counts


@dataclass
class IngestResult:
    artist: str
    songs_added: int
    songs_skipped: int
    words_indexed: int


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s or "unknown"


def _lyrics_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _upsert_artist(session: Session, name: str, genius_id: int | None) -> Artist:
    if genius_id is not None:
        existing = session.scalar(select(Artist).where(Artist.genius_id == genius_id))
        if existing:
            return existing
    existing = session.scalar(select(Artist).where(Artist.name == name))
    if existing:
        if genius_id and not existing.genius_id:
            existing.genius_id = genius_id
        return existing
    artist = Artist(name=name, slug=_slugify(name), genius_id=genius_id)
    session.add(artist)
    session.flush()
    return artist


def _upsert_genre(session: Session, name: str) -> Genre:
    existing = session.scalar(select(Genre).where(Genre.name == name))
    if existing:
        return existing
    genre = Genre(name=name)
    session.add(genre)
    session.flush()
    return genre


def _link_genres(session: Session, artist: Artist, genre_names: list[str], source: GenreSource) -> None:
    existing_ids = {link.genre_id for link in artist.genre_links}
    for raw in genre_names:
        name = raw.strip().lower()
        if not name:
            continue
        genre = _upsert_genre(session, name)
        if genre.id in existing_ids:
            continue
        session.add(ArtistGenre(artist_id=artist.id, genre_id=genre.id, source=source))
        existing_ids.add(genre.id)


def _get_or_create_word(session: Session, cache: dict[str, Word], text: str) -> Word:
    if text in cache:
        return cache[text]
    existing = session.scalar(select(Word).where(Word.text == text))
    if existing:
        cache[text] = existing
        return existing
    word = Word(text=text, rhyme_key=compute_rhyme_key(text))
    session.add(word)
    session.flush()
    cache[text] = word
    return word


def _ingest_song_row(session: Session, artist: Artist, fs: FetchedSong, word_cache: dict[str, Word]) -> tuple[Song | None, int]:
    lyrics_hash = _lyrics_hash(fs.raw_lyrics)
    existing = session.scalar(
        select(Song).where(Song.artist_id == artist.id, Song.title == fs.title)
    )
    if existing and existing.lyrics_hash == lyrics_hash:
        return None, 0

    song = existing or Song(artist_id=artist.id, title=fs.title)
    song.genius_id = fs.genius_id or song.genius_id
    song.album = fs.album or song.album
    song.year = fs.year or song.year
    song.raw_lyrics = fs.raw_lyrics
    song.lyrics_hash = lyrics_hash
    if existing is None:
        session.add(song)
    session.flush()

    # Re-index word counts: wipe existing rows for this song, then insert fresh.
    session.query(SongWord).filter(SongWord.song_id == song.id).delete(synchronize_session=False)

    counts = word_counts(fs.raw_lyrics)
    rows = []
    for text, count in counts.items():
        word = _get_or_create_word(session, word_cache, text)
        rows.append({"song_id": song.id, "word_id": word.id, "count": count})
    if rows:
        session.bulk_insert_mappings(SongWord, rows)
    session.flush()
    return song, len(rows)


def ingest_fetched_artist(session: Session, fa: FetchedArtist) -> IngestResult:
    artist = _upsert_artist(session, fa.name, fa.genius_id)
    _link_genres(session, artist, fa.genres, GenreSource.GENIUS)

    word_cache: dict[str, Word] = {}
    added = 0
    skipped = 0
    total_words = 0
    for fs in fa.songs:
        song, word_count = _ingest_song_row(session, artist, fs, word_cache)
        if song is None:
            skipped += 1
        else:
            added += 1
            total_words += word_count
    return IngestResult(
        artist=artist.name,
        songs_added=added,
        songs_skipped=skipped,
        words_indexed=total_words,
    )


def ingest_artist(session: Session, name: str, max_songs: int = 25) -> IngestResult:
    fa = fetch_artist(name, max_songs=max_songs)
    return ingest_fetched_artist(session, fa)


def ingest_song(session: Session, artist_name: str, title: str) -> IngestResult:
    fa, _ = fetch_song(artist_name, title)
    return ingest_fetched_artist(session, fa)


def ingest_raw_song(
    session: Session,
    artist_name: str,
    title: str,
    lyrics: str,
    genres: list[str] | None = None,
    album: str | None = None,
    year: int | None = None,
) -> IngestResult:
    """Ingest lyrics from an in-memory string. Used by tests and manual imports."""
    fa = FetchedArtist(
        name=artist_name,
        genius_id=None,
        genres=genres or [],
        songs=[
            FetchedSong(
                title=title,
                genius_id=None,
                album=album,
                year=year,
                raw_lyrics=lyrics,
            )
        ],
    )
    return ingest_fetched_artist(session, fa)
