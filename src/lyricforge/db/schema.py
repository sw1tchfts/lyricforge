from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class GenreSource(str, enum.Enum):
    GENIUS = "genius"
    MANUAL = "manual"


class Artist(Base):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    genius_id: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)

    songs: Mapped[list["Song"]] = relationship(back_populates="artist", cascade="all, delete-orphan")
    genre_links: Mapped[list["ArtistGenre"]] = relationship(
        back_populates="artist", cascade="all, delete-orphan"
    )


class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)

    artist_links: Mapped[list["ArtistGenre"]] = relationship(back_populates="genre")


class ArtistGenre(Base):
    __tablename__ = "artist_genres"

    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), primary_key=True)
    genre_id: Mapped[int] = mapped_column(ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True)
    source: Mapped[GenreSource] = mapped_column(
        Enum(GenreSource, name="genre_source"), nullable=False, default=GenreSource.GENIUS
    )

    artist: Mapped[Artist] = relationship(back_populates="genre_links")
    genre: Mapped[Genre] = relationship(back_populates="artist_links")

    __table_args__ = (Index("ix_artist_genres_genre_id", "genre_id"),)


class Song(Base):
    __tablename__ = "songs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    genius_id: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    album: Mapped[str | None] = mapped_column(String(512), nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_lyrics: Mapped[str | None] = mapped_column(Text, nullable=True)
    lyrics_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    artist: Mapped[Artist] = relationship(back_populates="songs")
    song_words: Mapped[list["SongWord"]] = relationship(
        back_populates="song", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("artist_id", "title", name="uq_artist_title"),
    )


class Word(Base):
    __tablename__ = "words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    rhyme_key: Mapped[str | None] = mapped_column(String(128), nullable=True)

    song_links: Mapped[list["SongWord"]] = relationship(back_populates="word")

    __table_args__ = (Index("ix_words_rhyme_key", "rhyme_key"),)


class SongWord(Base):
    __tablename__ = "song_words"

    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), primary_key=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id", ondelete="CASCADE"), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    song: Mapped[Song] = relationship(back_populates="song_words")
    word: Mapped[Word] = relationship(back_populates="song_links")

    __table_args__ = (Index("ix_song_words_word_id", "word_id"),)
