from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...ingest import service as ingest_service
from ...ingest.genius import GeniusUnavailable
from ..deps import db_session

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


class IngestArtistBody(BaseModel):
    name: str = Field(..., min_length=1)
    max_songs: int = Field(25, ge=1, le=200)


class IngestSongBody(BaseModel):
    artist: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)


class IngestRawBody(BaseModel):
    artist: str
    title: str
    lyrics: str
    genres: list[str] | None = None
    album: str | None = None
    year: int | None = None


class IngestResponse(BaseModel):
    artist: str
    songs_added: int
    songs_skipped: int
    words_indexed: int


def _as_response(result) -> IngestResponse:
    return IngestResponse(
        artist=result.artist,
        songs_added=result.songs_added,
        songs_skipped=result.songs_skipped,
        words_indexed=result.words_indexed,
    )


@router.post("/artist", response_model=IngestResponse)
def ingest_artist(body: IngestArtistBody, session: Session = Depends(db_session)) -> IngestResponse:
    try:
        result = ingest_service.ingest_artist(session, body.name, max_songs=body.max_songs)
    except GeniusUnavailable as e:
        raise HTTPException(status_code=502, detail=str(e))
    return _as_response(result)


@router.post("/song", response_model=IngestResponse)
def ingest_song(body: IngestSongBody, session: Session = Depends(db_session)) -> IngestResponse:
    try:
        result = ingest_service.ingest_song(session, body.artist, body.title)
    except GeniusUnavailable as e:
        raise HTTPException(status_code=502, detail=str(e))
    return _as_response(result)


@router.post("/raw", response_model=IngestResponse)
def ingest_raw(body: IngestRawBody, session: Session = Depends(db_session)) -> IngestResponse:
    result = ingest_service.ingest_raw_song(
        session,
        artist_name=body.artist,
        title=body.title,
        lyrics=body.lyrics,
        genres=body.genres,
        album=body.album,
        year=body.year,
    )
    return _as_response(result)
