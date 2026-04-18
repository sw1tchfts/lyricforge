from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...db import Artist, ArtistGenre, Genre, Song
from ..deps import db_session

router = APIRouter(prefix="/api", tags=["catalog"])


class ArtistOut(BaseModel):
    id: int
    name: str
    slug: str
    genius_id: int | None
    song_count: int
    genres: list[str]


class GenreOut(BaseModel):
    id: int
    name: str
    artist_count: int


class SongOut(BaseModel):
    id: int
    artist: str
    title: str
    album: str | None
    year: int | None


@router.get("/artists", response_model=list[ArtistOut])
def list_artists(session: Session = Depends(db_session)) -> list[ArtistOut]:
    song_counts = dict(session.execute(
        select(Song.artist_id, func.count(Song.id)).group_by(Song.artist_id)
    ).all())

    genre_rows = session.execute(
        select(ArtistGenre.artist_id, Genre.name)
        .join(Genre, Genre.id == ArtistGenre.genre_id)
    ).all()
    genres_by_artist: dict[int, list[str]] = {}
    for artist_id, gname in genre_rows:
        genres_by_artist.setdefault(artist_id, []).append(gname)

    artists = session.execute(select(Artist).order_by(Artist.name)).scalars().all()
    return [
        ArtistOut(
            id=a.id,
            name=a.name,
            slug=a.slug,
            genius_id=a.genius_id,
            song_count=int(song_counts.get(a.id, 0)),
            genres=sorted(genres_by_artist.get(a.id, [])),
        )
        for a in artists
    ]


@router.get("/genres", response_model=list[GenreOut])
def list_genres(session: Session = Depends(db_session)) -> list[GenreOut]:
    rows = session.execute(
        select(Genre.id, Genre.name, func.count(ArtistGenre.artist_id))
        .join(ArtistGenre, ArtistGenre.genre_id == Genre.id, isouter=True)
        .group_by(Genre.id, Genre.name)
        .order_by(Genre.name)
    ).all()
    return [GenreOut(id=i, name=n, artist_count=int(c)) for i, n, c in rows]


@router.get("/songs", response_model=list[SongOut])
def list_songs(
    artist: str | None = None,
    limit: int = 100,
    session: Session = Depends(db_session),
) -> list[SongOut]:
    q = (
        select(Song.id, Artist.name, Song.title, Song.album, Song.year)
        .join(Artist, Artist.id == Song.artist_id)
        .order_by(Artist.name, Song.title)
        .limit(limit)
    )
    if artist:
        q = q.where(Artist.name == artist)
    rows = session.execute(q).all()
    return [SongOut(id=i, artist=a, title=t, album=al, year=y) for i, a, t, al, y in rows]
