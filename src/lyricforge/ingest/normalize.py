from __future__ import annotations

import re
from collections import Counter

_SECTION_TAG_RE = re.compile(r"\[[^\]]*\]")
_TOKEN_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_GENIUS_FOOTER_RE = re.compile(r"\d*\s*embed\s*$", re.IGNORECASE)
_LYRICS_HEADER_RE = re.compile(r"^.*lyrics\s*\n", re.IGNORECASE)


def clean_lyrics(raw: str) -> str:
    """Strip Genius formatting noise: section tags, 'Embed' footer, 'Song Title Lyrics' header."""
    if not raw:
        return ""
    text = raw
    text = _LYRICS_HEADER_RE.sub("", text, count=1)
    text = _SECTION_TAG_RE.sub(" ", text)
    text = _GENIUS_FOOTER_RE.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def tokenize(text: str) -> list[str]:
    """Lowercase tokens, keep internal apostrophes ('don't' stays 'don't')."""
    if not text:
        return []
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]


def word_counts(text: str) -> Counter[str]:
    return Counter(tokenize(clean_lyrics(text)))
