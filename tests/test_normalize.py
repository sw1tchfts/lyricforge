from lyricforge.ingest.normalize import clean_lyrics, tokenize, word_counts


def test_clean_strips_section_tags():
    raw = "[Verse 1]\nHello world\n[Chorus]\nGoodbye world"
    cleaned = clean_lyrics(raw)
    assert "[Verse 1]" not in cleaned
    assert "[Chorus]" not in cleaned
    assert "Hello world" in cleaned
    assert "Goodbye world" in cleaned


def test_clean_strips_genius_header():
    raw = "Song Title Lyrics\n[Verse 1]\nHello there"
    cleaned = clean_lyrics(raw)
    assert "Lyrics" not in cleaned.split("\n")[0]
    assert "Hello there" in cleaned


def test_clean_strips_embed_footer():
    raw = "hello world\n42Embed"
    cleaned = clean_lyrics(raw)
    assert "Embed" not in cleaned
    assert "hello world" in cleaned


def test_tokenize_lowercases_and_keeps_apostrophes():
    assert tokenize("Don't Stop Believing!") == ["don't", "stop", "believing"]


def test_tokenize_drops_numbers_and_punctuation():
    assert tokenize("hello, 123 world!") == ["hello", "world"]


def test_word_counts_aggregates():
    raw = "[Chorus]\nlove love LOVE\nhate"
    counts = word_counts(raw)
    assert counts["love"] == 3
    assert counts["hate"] == 1
