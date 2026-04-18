from fastapi.testclient import TestClient

from lyricforge.api.app import create_app


LYRICS_RAP = """\
[Verse]
I see gold in the night
Shining bold and so bright
Hold me tight, love love love
"""


def _client(wire_global_session):
    app = create_app()
    return TestClient(app)


def test_ingest_raw_and_query_roundtrip(wire_global_session):
    client = _client(wire_global_session)

    r = client.post(
        "/api/ingest/raw",
        json={
            "artist": "Test Artist",
            "title": "Gold",
            "lyrics": LYRICS_RAP,
            "genres": ["rap"],
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["songs_added"] == 1
    assert body["words_indexed"] > 0

    # top words
    r = client.get("/api/words/top", params={"artist": "Test Artist", "limit": 20})
    assert r.status_code == 200
    words = [row["word"] for row in r.json()]
    assert "love" in words
    assert "gold" in words

    # word stats
    r = client.get("/api/words/love/stats")
    assert r.status_code == 200
    stats = r.json()
    assert stats["total"] == 3
    assert stats["per_artist"]["Test Artist"] == 3
    assert stats["per_genre"]["rap"] == 3

    # rhymes
    r = client.get("/api/rhymes/gold", params={"genre": "rap"})
    assert r.status_code == 200
    rhymes = [row["word"] for row in r.json()]
    assert any(w in rhymes for w in {"bold", "hold"})

    # catalog
    r = client.get("/api/artists")
    assert r.status_code == 200
    assert any(a["name"] == "Test Artist" for a in r.json())

    r = client.get("/api/genres")
    assert r.status_code == 200
    assert any(g["name"] == "rap" for g in r.json())


def test_compare_endpoint(wire_global_session):
    client = _client(wire_global_session)
    client.post(
        "/api/ingest/raw",
        json={"artist": "A", "title": "S1", "lyrics": "gold bold hold bright", "genres": ["rap"]},
    )
    client.post(
        "/api/ingest/raw",
        json={"artist": "B", "title": "S2", "lyrics": "gold fold told", "genres": ["rock"]},
    )
    r = client.get("/api/compare", params={"a": "A", "b": "B"})
    assert r.status_code == 200
    body = r.json()
    assert "gold" in body["shared"]
    assert "bright" in body["unique_a"]
    assert "fold" in body["unique_b"]


def test_manual_genre_override(wire_global_session):
    client = _client(wire_global_session)
    client.post(
        "/api/ingest/raw",
        json={"artist": "Override Artist", "title": "T", "lyrics": "hello world", "genres": ["pop"]},
    )
    artists = client.get("/api/artists").json()
    artist_id = next(a["id"] for a in artists if a["name"] == "Override Artist")

    r = client.post(
        f"/api/artists/{artist_id}/genres",
        json={"add": ["conscious rap"], "remove": ["pop"]},
    )
    assert r.status_code == 200
    result = r.json()
    assert "conscious rap" in result["genres"]
    assert "pop" not in result["genres"]


def test_home_page_renders(wire_global_session):
    client = _client(wire_global_session)
    r = client.get("/")
    assert r.status_code == 200
    assert "LyricForge" in r.text
