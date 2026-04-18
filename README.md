# LyricForge

Extract lyrics from Genius and build your own searchable word dictionary. Compare
what words an artist uses most, find rhymes within a genre's corpus, and see how
word usage varies across artists and genres.

## Features

- **Ingest** an artist's catalog or a single song via the Genius API (metadata)
  plus HTML scrape (lyrics body), using [`lyricsgenius`](https://pypi.org/project/lyricsgenius/).
- **Dictionary**: every word ingested is stored with per-song counts, making every
  aggregate query a single indexed SQL statement.
- **Rhyme detection** via CMU Pronouncing Dictionary
  ([`pronouncing`](https://pypi.org/project/pronouncing/)), matching on the
  phonemic rhyming-part.
- **Filters**: by artist, by genre, by minimum count.
- **Compare** two artists: shared vocabulary, unique to each, Jaccard similarity.
- **REST API** (FastAPI, auto-documented at `/docs`) and a lightweight
  HTMX-driven web UI.

## Install

```bash
git clone <this-repo>
cd lyricforge
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

cp .env.example .env
# edit .env and set GENIUS_ACCESS_TOKEN=...
```

Get a free Genius API token at <https://genius.com/api-clients>.

## Run

```bash
uvicorn lyricforge.api.app:app --reload
```

- Web UI: <http://localhost:8000/>
- API docs: <http://localhost:8000/docs>

## Usage

### Ingest an artist

```bash
curl -X POST localhost:8000/api/ingest/artist \
     -H 'Content-Type: application/json' \
     -d '{"name": "Kendrick Lamar", "max_songs": 25}'
```

### Top words for an artist

```bash
curl 'localhost:8000/api/words/top?artist=Kendrick%20Lamar&limit=20'
```

### Rhymes for a word within a genre

```bash
curl 'localhost:8000/api/rhymes/gold?genre=rap&limit=30'
```

### Word stats across genres and artists

```bash
curl 'localhost:8000/api/words/love/stats'
```

### Compare two artists

```bash
curl 'localhost:8000/api/compare?a=Kendrick%20Lamar&b=Drake&top=100'
```

### Manually override an artist's genres

```bash
curl -X POST localhost:8000/api/artists/1/genres \
     -H 'Content-Type: application/json' \
     -d '{"add": ["conscious rap"], "remove": ["pop"]}'
```

## Tests

```bash
pytest -q
```

## How it works

```
fetch (lyricsgenius) -> normalize (strip [Verse], lowercase, tokenize)
                     -> upsert artist/song/words
                     -> store rhyme_key (pronouncing.rhyming_part)
                     -> song_words fact table (song_id, word_id, count)
```

Every analytic query — top words, rhymes, per-genre stats, comparisons — is a
parameterized aggregate over `song_words` joined with the appropriate filter
tables.

## Notes

- Genius lyrics are copyrighted. This project stores them locally for personal
  research. If you deploy this publicly, drop `songs.raw_lyrics` and serve only
  aggregated statistics.
- CMU Pronouncing Dictionary does not cover slang or proper nouns. Out-of-vocab
  words are stored with `rhyme_key = NULL` and skipped in rhyme queries.
- SQLite handles this workload comfortably. Swap to Postgres by changing the
  connection URL in `lyricforge.db.session` — the SQLAlchemy models are portable.
