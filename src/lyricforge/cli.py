from __future__ import annotations

import argparse
import json
import sys

from .analysis import compare_artists, rhymes_for_word, top_words, word_stats
from .db import init_db, session_scope
from .ingest import service as ingest_service
from .ingest.genius import GeniusUnavailable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lyricforge")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ingest = sub.add_parser("ingest", help="Ingest an artist from Genius")
    p_ingest.add_argument("artist")
    p_ingest.add_argument("--max-songs", type=int, default=25)

    p_song = sub.add_parser("ingest-song", help="Ingest a single song from Genius")
    p_song.add_argument("artist")
    p_song.add_argument("title")

    p_top = sub.add_parser("top", help="Show top words")
    p_top.add_argument("--artist")
    p_top.add_argument("--genre")
    p_top.add_argument("--limit", type=int, default=25)

    p_rhymes = sub.add_parser("rhymes", help="Find rhymes for a word in the corpus")
    p_rhymes.add_argument("word")
    p_rhymes.add_argument("--artist")
    p_rhymes.add_argument("--genre")
    p_rhymes.add_argument("--limit", type=int, default=25)

    p_stats = sub.add_parser("stats", help="Word stats by artist and genre")
    p_stats.add_argument("word")

    p_cmp = sub.add_parser("compare", help="Compare two artists' vocabularies")
    p_cmp.add_argument("a")
    p_cmp.add_argument("b")
    p_cmp.add_argument("--top", type=int, default=100)

    args = parser.parse_args(argv)
    init_db()

    with session_scope() as session:
        if args.cmd == "ingest":
            try:
                result = ingest_service.ingest_artist(session, args.artist, max_songs=args.max_songs)
            except GeniusUnavailable as e:
                print(f"error: {e}", file=sys.stderr)
                return 2
            print(json.dumps(result.__dict__, indent=2))
        elif args.cmd == "ingest-song":
            try:
                result = ingest_service.ingest_song(session, args.artist, args.title)
            except GeniusUnavailable as e:
                print(f"error: {e}", file=sys.stderr)
                return 2
            print(json.dumps(result.__dict__, indent=2))
        elif args.cmd == "top":
            rows = top_words(session, artist=args.artist, genre=args.genre, limit=args.limit)
            for r in rows:
                print(f"{r.count:>6}  {r.word}")
        elif args.cmd == "rhymes":
            rows = rhymes_for_word(session, args.word, artist=args.artist, genre=args.genre, limit=args.limit)
            for r in rows:
                print(f"{r.count:>6}  {r.word}")
        elif args.cmd == "stats":
            stats = word_stats(session, args.word)
            print(json.dumps({
                "word": stats.word,
                "total": stats.total,
                "per_artist": stats.per_artist,
                "per_genre": stats.per_genre,
            }, indent=2))
        elif args.cmd == "compare":
            result = compare_artists(session, args.a, args.b, top=args.top)
            print(f"Jaccard: {result.jaccard:.3f}")
            print(f"shared ({len(result.shared)}): {', '.join(result.shared[:50])}")
            print(f"only {result.artist_a} ({len(result.unique_a)}): {', '.join(result.unique_a[:50])}")
            print(f"only {result.artist_b} ({len(result.unique_b)}): {', '.join(result.unique_b[:50])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
