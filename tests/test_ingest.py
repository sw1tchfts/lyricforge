from lyricforge.analysis import compare_artists, rhymes_for_word, top_words, word_stats
from lyricforge.ingest.service import ingest_raw_song


LYRICS_A = """\
[Verse 1]
I see gold in the night
Shining bold and so bright
[Chorus]
Love love love the way you hold me tight
"""

LYRICS_B = """\
[Verse]
Rolling stones never fold
Telling stories never told
Love is the way, the light, the gold
"""


def _seed_corpus(session):
    ingest_raw_song(
        session,
        artist_name="Artist A",
        title="Gold Song",
        lyrics=LYRICS_A,
        genres=["rap"],
    )
    ingest_raw_song(
        session,
        artist_name="Artist B",
        title="Told Song",
        lyrics=LYRICS_B,
        genres=["rap", "rock"],
    )


def test_ingest_indexes_words(session):
    _seed_corpus(session)

    rows = top_words(session, limit=50)
    by_word = {r.word: r.count for r in rows}
    assert by_word["gold"] == 2  # appears in both songs
    assert by_word["love"] >= 3


def test_top_words_filtered_by_artist(session):
    _seed_corpus(session)
    rows = top_words(session, artist="Artist A", limit=50)
    words = {r.word for r in rows}
    assert "bright" in words
    assert "fold" not in words  # fold only appears in Artist B


def test_top_words_filtered_by_genre(session):
    _seed_corpus(session)
    rock_rows = top_words(session, genre="rock", limit=50)
    rock_words = {r.word for r in rock_rows}
    # Only Artist B is tagged rock, so 'fold' (B-only) must be present and 'bright' (A-only) absent.
    assert "fold" in rock_words
    assert "bright" not in rock_words


def test_rhymes_for_gold_in_corpus(session):
    _seed_corpus(session)
    rhymes = rhymes_for_word(session, "gold", limit=50)
    words = {r.word for r in rhymes}
    # "bold", "hold", "fold", "told" all rhyme with "gold" via CMUdict
    assert "gold" not in words  # excluded
    assert any(w in words for w in {"bold", "hold", "fold", "told"})


def test_rhymes_filtered_by_genre(session):
    _seed_corpus(session)
    rock_rhymes = {r.word for r in rhymes_for_word(session, "gold", genre="rock", limit=50)}
    # bright is not a rhyme of gold anyway, but fold/told/bold/hold must be restricted to rock-tagged
    # Artist B (rap+rock) has fold, told; Artist A (rap only) has bold, hold.
    assert any(w in rock_rhymes for w in {"fold", "told"})
    assert "bold" not in rock_rhymes
    assert "hold" not in rock_rhymes


def test_word_stats_reports_breakdown(session):
    _seed_corpus(session)
    stats = word_stats(session, "gold")
    assert stats.total == 2
    assert stats.per_artist == {"Artist A": 1, "Artist B": 1}
    assert stats.per_genre.get("rap") == 2  # both artists are rap
    assert stats.per_genre.get("rock") == 1  # only artist B is rock


def test_compare_two_artists(session):
    _seed_corpus(session)
    result = compare_artists(session, "Artist A", "Artist B", top=100)
    assert "gold" in result.shared
    assert "bright" in result.unique_a
    assert "fold" in result.unique_b
    assert 0.0 < result.jaccard < 1.0


def test_reingest_same_lyrics_is_idempotent(session):
    _seed_corpus(session)
    before = {r.word: r.count for r in top_words(session, limit=500)}
    _seed_corpus(session)
    after = {r.word: r.count for r in top_words(session, limit=500)}
    assert before == after
