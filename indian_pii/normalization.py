"""Shared numeral normalisation.

Non-ASCII decimal digits are normalised to ASCII before matching, so
Devanagari (२३४५), Arabic-Indic and fullwidth numerals detect like their
ASCII spellings. The map is 1:1 per character, so match spans still align
with the caller's original string. Same set as the JS implementation.

Lives in its own module so every integration path (``detect``'s
span-claiming scan and the optional Presidio recognizers) normalises
exactly the same way — the raw-pattern Presidio path used to skip it
entirely and miss Devanagari-digit input that ``detect`` found.
"""

# Non-ASCII decimal digits (the ranges below).
_DIGIT_RANGES = (
    0x0660,  # Arabic-Indic ٠
    0x06F0,  # Extended Arabic-Indic ۰
    0x0966,  # Devanagari ०
    0x09E6,  # Bengali ০
    0x0A66,  # Gurmukhi ੦
    0x0AE6,  # Gujarati ੦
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


def normalize_digits(text):
    """ASCII-normalised copy of ``text`` (same length, same offsets)."""
    return str(text).translate(_DIGIT_TABLE)
