"""Region-independent text normalisation shared by all recognizers.

The digit map and whitespace contract match the JavaScript implementation
character for character so match spans and validators agree across runtimes.
"""

import re

# Non-ASCII decimal digits normalised to ASCII 0-9 (1:1 per character, so
# match spans remain valid against the original text).
_DIGIT_RANGES = (
    0x0660,  # Arabic-Indic
    0x06F0,  # Extended Arabic-Indic
    0x0966,  # Devanagari
    0x09E6,  # Bengali
    0x0A66,  # Gurmukhi
    0x0AE6,  # Gujarati
    0x0B66,  # Oriya
    0x0BE6,  # Tamil
    0x0C66,  # Telugu
    0x0CE6,  # Kannada
    0x0D66,  # Malayalam
    0xFF10,  # Fullwidth
)
_DIGIT_TABLE = {
    base + offset: str(offset) for base in _DIGIT_RANGES for offset in range(10)
}
_ASCII_DIGITS = frozenset("0123456789")

# ECMAScript \s / String.prototype.trim() character set.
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
    """Return an ASCII-digit normalised copy of ``text`` (same length)."""
    return str(text).translate(_DIGIT_TABLE)


def strip_whitespace(text):
    """Trim exactly the characters JavaScript's ``trim()`` trims."""
    return str(text).strip(_WHITESPACE_CHARS)


def collapse_whitespace(text):
    """Trim and collapse runs of shared-contract whitespace to one space."""
    return _WHITESPACE_RUN.sub(" ", strip_whitespace(text))


def ascii_digits(value):
    """Keep only ASCII digits (matching JavaScript's ``/\\D/g`` strip)."""
    return "".join(ch for ch in str(value) if ch in _ASCII_DIGITS)
