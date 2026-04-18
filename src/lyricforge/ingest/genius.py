from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..config import settings


@dataclass
class FetchedSong:
    title: str
    genius_id: int | None
    album: str | None
    year: int | None
    raw_lyrics: str


@dataclass
class FetchedArtist:
    name: str
    genius_id: int | None
    genres: list[str]
    songs: list[FetchedSong]


class GeniusUnavailable(RuntimeError):
    pass


def _client() -> Any:
    if not settings.genius_access_token:
        raise GeniusUnavailable(
            "GENIUS_ACCESS_TOKEN is not set. Add it to your .env or environment."
        )
    try:
        import lyricsgenius
    except ImportError as e:
        raise GeniusUnavailable("lyricsgenius is not installed.") from e

    genius = lyricsgenius.Genius(
        settings.genius_access_token,
        skip_non_songs=True,
        excluded_terms=["(Remix)", "(Live)"],
        remove_section_headers=False,
        verbose=False,
        timeout=15,
        retries=2,
    )
    return genius


def _extract_tags(raw_tags: Any) -> list[str]:
    out: list[str] = []
    if not raw_tags:
        return out
    for tag in raw_tags:
        if isinstance(tag, dict):
            name = tag.get("name") or tag.get("slug")
        else:
            name = str(tag)
        if name:
            out.append(name.strip().lower())
    return out


def fetch_artist(name: str, max_songs: int = 25) -> FetchedArtist:
    client = _client()
    artist = client.search_artist(name, max_songs=max_songs, sort="popularity", include_features=False)
    if artist is None:
        raise GeniusUnavailable(f"Artist not found on Genius: {name!r}")

    genres = _extract_tags(getattr(artist, "tags", None))
    songs: list[FetchedSong] = []
    for s in artist.songs or []:
        raw = getattr(s, "lyrics", "") or ""
        if not raw.strip():
            continue
        songs.append(
            FetchedSong(
                title=s.title,
                genius_id=getattr(s, "id", None),
                album=getattr(s, "album", None),
                year=_year_of(getattr(s, "year", None)),
                raw_lyrics=raw,
            )
        )
    return FetchedArtist(
        name=artist.name,
        genius_id=getattr(artist, "id", None),
        genres=genres,
        songs=songs,
    )


def fetch_song(artist: str, title: str) -> tuple[FetchedArtist, FetchedSong]:
    client = _client()
    song = client.search_song(title, artist)
    if song is None or not getattr(song, "lyrics", None):
        raise GeniusUnavailable(f"Song not found on Genius: {artist!r} — {title!r}")
    fetched_song = FetchedSong(
        title=song.title,
        genius_id=getattr(song, "id", None),
        album=getattr(song, "album", None),
        year=_year_of(getattr(song, "year", None)),
        raw_lyrics=song.lyrics,
    )
    primary_artist = getattr(song, "primary_artist", None) or getattr(song, "artist", None)
    if isinstance(primary_artist, dict):
        art_name = primary_artist.get("name", artist)
        art_id = primary_artist.get("id")
        art_tags = _extract_tags(primary_artist.get("tags"))
    else:
        art_name = getattr(primary_artist, "name", artist)
        art_id = getattr(primary_artist, "id", None)
        art_tags = _extract_tags(getattr(primary_artist, "tags", None))

    return (
        FetchedArtist(name=art_name, genius_id=art_id, genres=art_tags, songs=[fetched_song]),
        fetched_song,
    )


def _year_of(val: Any) -> int | None:
    if val is None:
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        m = val[:4]
        return int(m) if m.isdigit() else None
    return None
