from .compare import compare_artists
from .genre_stats import word_stats
from .rhymes import compute_rhyme_key, rhymes_for_word
from .words import top_words

__all__ = [
    "compare_artists",
    "word_stats",
    "compute_rhyme_key",
    "rhymes_for_word",
    "top_words",
]
