"""Generic context-keyword matching and strength rules.

No country-specific rules live here: recognizers declare their keywords and
optional hooks, and the engine applies them generically.
"""

import re
from functools import lru_cache

from .normalization import WHITESPACE_CLASS, collapse_whitespace

# Explicit ASCII/Indic boundary class mirrors JavaScript's context boundaries.
KEYWORD_BOUNDARY_CLASS = "A-Za-z0-9_\u0900-\u0D7F"
_HAS_LETTER_RE = re.compile(r"[A-Za-z\u0900-\u0D7F]")

CONTEXT_WINDOW = 40
NEGATIVE_CONTEXT_LOOKBEHIND = 64


def _normalize_keyword(word):
    if not isinstance(word, str):
        raise TypeError("context keywords must be strings")
    normalized = collapse_whitespace(word)
    if not normalized:
        raise ValueError("context keywords must be non-empty strings")
    return normalized


@lru_cache(maxsize=512)
def _compiled_keywords(words):
    patterns = []
    for word in words:
        normalized = _normalize_keyword(word)
        body = (WHITESPACE_CLASS + "+").join(
            re.escape(part) for part in normalized.split(" ")
        )
        patterns.append(
            re.compile(
                r"(?<![" + KEYWORD_BOUNDARY_CLASS + r"])"
                + body
                + r"(?![" + KEYWORD_BOUNDARY_CLASS + r"])",
                re.IGNORECASE | re.ASCII,
            )
        )
    return tuple(patterns)


def compile_context_keywords(words):
    """Compile a sequence of context keywords into reusable patterns."""
    if isinstance(words, str):
        raise TypeError(
            "context keywords must be an iterable of strings, not a string"
        )
    try:
        normalized = tuple(_normalize_keyword(word) for word in words)
    except TypeError:
        raise TypeError("context keywords must be an iterable of strings") from None
    return _compiled_keywords(normalized)


def has_keyword_match(words, window):
    """True when any keyword in ``words`` occurs in ``window``."""
    if not window or not _HAS_LETTER_RE.search(window):
        return False
    if not words:
        return False
    for pattern in _compiled_keywords(tuple(words)):
        if pattern.search(window):
            return True
    return False
