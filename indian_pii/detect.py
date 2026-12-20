"""Span-claiming detection over the identifier classes."""

import re
from dataclasses import dataclass

from .patterns import (
    CLASSES,
    CONTEXT_KEYWORDS,
    CONTEXT_WINDOW,
    PAN_HOLDERS,
    PLACEHOLDERS,
    REGEX,
)
from .validators import canonicalize, gstin_valid, luhn_valid, verhoeff_valid

# Non-ASCII decimal digits are normalised to ASCII before matching, so
# Devanagari (२३४५), Arabic-Indic and fullwidth numerals detect like their
# ASCII spellings. The map is 1:1 per character, so match spans still align
# with the caller's original string. Same set as the JS implementation.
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


def normalize_digits(text):
    """ASCII-normalised copy of ``text`` (same length, same offsets)."""
    return str(text).translate(_DIGIT_TABLE)


@dataclass(frozen=True)
class Identifier:
    """One accepted match."""

    start: int
    end: int
    text: str
    data_class: str
    # "strong" when the shape, a check digit or a nearby keyword vouches
    # for the match; "weak" when nothing does (shape-only classes away
    # from context). See patterns.CONTEXT_KEYWORDS. Detection never
    # changes with it: redact() redacts weak matches too.
    strength: str = "strong"

    @property
    def validated(self):
        """True when a check digit (not just the shape) accepted the match."""
        return self.data_class in ("aadhaar", "creditcard", "gstin")

    def __str__(self):
        return f"{self.data_class}: {self.text}"


def _valid_match(data_class, raw):
    if data_class == "aadhaar":
        return verhoeff_valid(canonicalize(data_class, raw))
    if data_class == "creditcard":
        return luhn_valid(canonicalize(data_class, raw))
    if data_class == "gstin":
        return gstin_valid(canonicalize(data_class, raw))
    return True


def _keyword_patterns(words):
    out = []
    for word in words:
        parts = [re.escape(part) for part in word.split()]
        out.append(re.compile(r"\b" + r"\s+".join(parts) + r"\b", re.IGNORECASE))
    return tuple(out)


_KEYWORD_RES = {
    data_class: _keyword_patterns(words) for data_class, words in CONTEXT_KEYWORDS.items()
}


def _strength(data_class, raw, window):
    """``"strong"`` or ``"weak"`` for an accepted match."""
    if data_class not in CONTEXT_KEYWORDS:
        return "strong"
    if data_class == "pan" and raw[3].upper() in PAN_HOLDERS:
        return "strong"  # a valid holder-type character
    for pattern in _KEYWORD_RES[data_class]:
        if pattern.search(window):
            return "strong"
    return "weak"


def detect(text, classes=None):
    """Accepted identifiers in ``text``, in priority order then left to right.

    ``classes`` optionally restricts the classes considered; the priority
    order of ``CLASSES`` is always respected. Digits from common Indic
    scripts and fullwidth forms are normalised before matching, and the
    ``@``-shaped classes (email, UPI) are skipped outright when the text
    contains no ``@`` -- a guard against quadratic regex backtracking on
    large ``@``-free inputs.
    """
    if not text:
        return []
    if classes:
        unknown = sorted(set(classes) - set(CLASSES))
        if unknown:
            raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    text = normalize_digits(text)
    has_at = "@" in text
    wanted = set(classes) if classes else set(CLASSES)
    claimed = []
    found = []
    for data_class in CLASSES:
        if data_class not in wanted:
            continue
        if not has_at and data_class in ("email", "upi"):
            continue
        for match in REGEX[data_class].finditer(text):
            start, end = match.span()
            if any(start < c_end and end > c_start for c_start, c_end in claimed):
                continue
            if not _valid_match(data_class, match.group()):
                continue
            claimed.append((start, end))
            window = text[max(0, start - CONTEXT_WINDOW) : min(len(text), end + CONTEXT_WINDOW)]
            found.append(
                Identifier(
                    start,
                    end,
                    match.group(),
                    data_class,
                    _strength(data_class, match.group(), window),
                )
            )
    return sorted(found, key=lambda i: i.start)


def count_matches(text):
    """Per-class counts and the total, without rewriting anything.

    ``strong_counts``/``strong_total`` count only the matches whose
    ``strength`` is ``"strong"`` -- the subset a governance policy can act
    on without guessing.
    """
    found = detect(text)
    counts = {}
    strong_counts = {}
    for ident in found:
        counts[ident.data_class] = counts.get(ident.data_class, 0) + 1
        if ident.strength == "strong":
            strong_counts[ident.data_class] = strong_counts.get(ident.data_class, 0) + 1
    return {
        "counts": counts,
        "total": len(found),
        "strong_counts": strong_counts,
        "strong_total": sum(strong_counts.values()),
    }


def redact(text, placeholder=None):
    """Replace every accepted identifier with a placeholder.

    ``placeholder`` may be a string (used for every class) or a mapping by
    class; the default is the per-class ``PLACEHOLDERS`` label.
    """
    if not text:
        return text
    out = []
    last = 0
    for ident in detect(text):
        out.append(text[last:ident.start])
        if isinstance(placeholder, dict):
            out.append(placeholder.get(ident.data_class, "<masked>"))
        elif placeholder:
            out.append(placeholder)
        else:
            out.append(PLACEHOLDERS[ident.data_class])
        last = ident.end
    out.append(text[last:])
    return "".join(out)
