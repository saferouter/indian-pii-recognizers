"""Shared text normalisation.

Non-ASCII decimal digits are normalised to ASCII before matching, so
Devanagari (२३४५), Arabic-Indic and fullwidth numerals detect like their
ASCII spellings. The map is 1:1 per character, so match spans still align
with the caller's original string. Same set as the JS implementation.

Whitespace helpers use the ECMAScript ``\\s`` / ``String.prototype.trim()``
character set so Python and JavaScript agree on trimming, collapsing and
word shapes. In particular, Python's Unicode whitespace includes U+001C to
U+001F and U+0085, which JavaScript does not; JavaScript includes U+FEFF,
which Python does not. The explicit set below is the shared contract.

Lives in its own module so every integration path (``detect``'s
span-claiming scan and the optional Presidio recognizers) normalises
exactly the same way — the raw-pattern Presidio path used to skip it
entirely and miss Devanagari-digit input that ``detect`` found.
"""

import re

# Non-ASCII decimal digits (the ranges below).
_DIGIT_RANGES = (
    0x0660,  # Arabic-Indic ٠
    0x06F0,  # Extended Arabic-Indic ۰
    0x0966,  # Devanagari ०
    0x09E6,  # Bengali ০
    0x0A66,  # Gurmukhi ੦
    0x0AE6,  # Gujarati ૦
    0x0B66,  # Oriya ୦
    0x0BE6,  # Tamil ௦
    0x0C66,  # Telugu ౦
    0x0CE6,  # Kannada ೦
    0x0D66,  # Malayalam ൦
    0xFF10,  # Fullwidth ０
)
_DIGIT_TABLE = {
    base + offset: str(offset) for base in _DIGIT_RANGES for offset in range(10)
}

# Character class matching ECMAScript \s (and therefore JS trim()).
WHITESPACE_CLASS = (
    r"[ \t\n\r\f\v\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]"
)
_WHITESPACE_CHARS = (
    " \t\n\r\f\v\u00a0\u1680"
    + "".join(chr(codepoint) for codepoint in range(0x2000, 0x200A + 1))
    + "\u2028\u2029\u202f\u205f\u3000\ufeff"
)
_WHITESPACE_RUN = re.compile(WHITESPACE_CLASS + "+")


def normalize_digits(text):
    """ASCII-normalised copy of ``text`` (same length, same offsets)."""
    return str(text).translate(_DIGIT_TABLE)


def strip_whitespace(text):
    """Trim exactly the characters JavaScript's ``trim()`` trims."""
    return str(text).strip(_WHITESPACE_CHARS)


def collapse_whitespace(text):
    """Trim and collapse runs of shared-contract whitespace to one space."""
    return _WHITESPACE_RUN.sub(" ", strip_whitespace(text))
