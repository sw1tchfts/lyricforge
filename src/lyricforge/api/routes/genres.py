from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...db import Artist, ArtistGenre, Genre, GenreSource
from ..deps import db_session

router = APIRouter(prefix="/api/artists", tags=["genres"])


class GenreOverrideBody(BaseModel):
    add: list[str] = []
    remove: list[str] = []


class GenreOverrideResponse(BaseModel):
    artist: str
    genres: list[str]


@router.post("/{artist_id}/genres", response_model=GenreOverrideResponse)
def override_genres(
    artist_id: int,
    body: GenreOverrideBody,
    session: Session = Depends(db_session),
) -> GenreOverrideResponse:
    artist = session.get(Artist, artist_id)
    if artist is None:
        raise HTTPException(status_code=404, detail=f"Artist {artist_id} not found")

    for raw in body.add:
        name = raw.strip().lower()
        if not name:
            continue
        genre = session.scalar(select(Genre).where(Genre.name == name))
        if genre is None:
            genre = Genre(name=name)
            session.add(genre)
            session.flush()
        existing = session.scalar(
            select(ArtistGenre).where(
                ArtistGenre.artist_id == artist.id, ArtistGenre.genre_id == genre.id
            )
        )
        if existing is None:
            session.add(
                ArtistGenre(artist_id=artist.id, genre_id=genre.id, source=GenreSource.MANUAL)
            )

    for raw in body.remove:
        name = raw.strip().lower()
        if not name:
            continue
        genre = session.scalar(select(Genre).where(Genre.name == name))
        if genre is None:
            continue
        link = session.scalar(
            select(ArtistGenre).where(
                ArtistGenre.artist_id == artist.id, ArtistGenre.genre_id == genre.id
            )
        )
        if link is not None:
            session.delete(link)

    session.flush()
    current = sorted(
        session.execute(
            select(Genre.name)
            .join(ArtistGenre, ArtistGenre.genre_id == Genre.id)
            .where(ArtistGenre.artist_id == artist.id)
        ).scalars().all()
    )
    return GenreOverrideResponse(artist=artist.name, genres=current)
