import pytest

from lyricforge.analysis.rhymes import compute_rhyme_key

pronouncing = pytest.importorskip("pronouncing")


def test_rhyme_key_matches_for_rhyming_pair():
    a = compute_rhyme_key("cat")
    b = compute_rhyme_key("bat")
    assert a is not None
    assert a == b


def test_rhyme_key_differs_for_non_rhymes():
    a = compute_rhyme_key("cat")
    b = compute_rhyme_key("dog")
    assert a is not None and b is not None
    assert a != b


def test_rhyme_key_oov_returns_none():
    key = compute_rhyme_key("xkvyzpqxy")
    assert key is None
