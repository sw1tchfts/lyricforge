from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..analysis import compare_artists, rhymes_for_word, top_words, word_stats
from ..db import Artist, ArtistGenre, Genre, Song, get_session, init_db
from sqlalchemy import func, select
from .deps import db_session
from .routes import catalog, genres, ingest, rhymes, words


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="LyricForge",
        description="Extract lyrics and analyze word usage across artists and genres.",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(ingest.router)
    app.include_router(catalog.router)
    app.include_router(words.router)
    app.include_router(rhymes.router)
    app.include_router(genres.router)

    web_dir = Path(__file__).resolve().parent.parent / "web"
    templates = Jinja2Templates(directory=str(web_dir / "templates"))
    static_dir = web_dir / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    from fastapi import Depends

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request, session: Session = Depends(db_session)) -> HTMLResponse:
        artists = _artists_with_counts(session)
        return templates.TemplateResponse(
            request, "index.html", {"artists": artists}
        )

    @app.get("/artist/{artist_id}", response_class=HTMLResponse)
    def artist_page(
        request: Request, artist_id: int, session: Session = Depends(db_session)
    ) -> HTMLResponse:
        artist = session.get(Artist, artist_id)
        if artist is None:
            return HTMLResponse("Artist not found", status_code=404)
        top = top_words(session, artist=artist.name, limit=40, min_length=2)
        linked_genres = sorted(
            session.execute(
                select(Genre.name)
                .join(ArtistGenre, ArtistGenre.genre_id == Genre.id)
                .where(ArtistGenre.artist_id == artist.id)
            ).scalars().all()
        )
        song_count = int(
            session.execute(
                select(func.count(Song.id)).where(Song.artist_id == artist.id)
            ).scalar() or 0
        )
        return templates.TemplateResponse(
            request,
            "artist.html",
            {
                "artist": artist,
                "top_words": top,
                "genres": linked_genres,
                "song_count": song_count,
            },
        )

    @app.get("/rhymes", response_class=HTMLResponse)
    def rhymes_page(
        request: Request,
        word: str | None = None,
        genre: str | None = None,
        artist: str | None = None,
        session: Session = Depends(db_session),
    ) -> HTMLResponse:
        results = []
        if word:
            results = rhymes_for_word(session, word, artist=artist, genre=genre, limit=100)
        all_genres = sorted(session.execute(select(Genre.name).order_by(Genre.name)).scalars().all())
        all_artists = sorted(session.execute(select(Artist.name).order_by(Artist.name)).scalars().all())
        return templates.TemplateResponse(
            request,
            "rhymes.html",
            {
                "word": word or "",
                "genre": genre or "",
                "artist": artist or "",
                "results": results,
                "all_genres": all_genres,
                "all_artists": all_artists,
            },
        )

    @app.get("/compare", response_class=HTMLResponse)
    def compare_page(
        request: Request,
        a: str | None = None,
        b: str | None = None,
        session: Session = Depends(db_session),
    ) -> HTMLResponse:
        result = None
        if a and b:
            result = compare_artists(session, a, b, top=100)
        all_artists = sorted(session.execute(select(Artist.name).order_by(Artist.name)).scalars().all())
        return templates.TemplateResponse(
            request,
            "compare.html",
            {
                "a": a or "",
                "b": b or "",
                "result": result,
                "all_artists": all_artists,
            },
        )

    @app.get("/word/{word}", response_class=HTMLResponse)
    def word_page(
        request: Request, word: str, session: Session = Depends(db_session)
    ) -> HTMLResponse:
        stats = word_stats(session, word)
        return templates.TemplateResponse(
            request, "word.html", {"stats": stats}
        )

    return app


def _artists_with_counts(session: Session) -> list[dict]:
    rows = session.execute(
        select(Artist.id, Artist.name, func.count(Song.id))
        .join(Song, Song.artist_id == Artist.id, isouter=True)
        .group_by(Artist.id, Artist.name)
        .order_by(Artist.name)
    ).all()
    return [{"id": i, "name": n, "song_count": int(c)} for i, n, c in rows]


app = create_app()
