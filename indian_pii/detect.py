"""Span-claiming detection over the identifier classes."""

import bisect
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

_HAS_LETTER_RE = re.compile(r"[A-Za-z]")


def _overlaps(starts, ends, start, end):
    """Does [start, end) overlap any interval in a sorted, disjoint list?

    ``detect`` keeps two such lists -- spans accepted by fully processed
    classes, and spans accepted so far by the class in flight (``finditer``
    yields candidates in ascending order and overlapping candidates are
    rejected, so appends keep each list sorted and disjoint). Two binary
    searches per candidate replace the old linear scan over every claimed
    span, which made match-dense text (a wide CSV of phone numbers, say)
    quadratic in the number of matches.
    """
    i = bisect.bisect_right(starts, start) - 1
    if i >= 0 and ends[i] > start:
        return True
    return i + 1 < len(starts) and starts[i + 1] < end


def _merge_spans(a_starts, a_ends, b_starts, b_ends):
    """Union of two sorted, disjoint interval lists, as fresh lists."""
    starts, ends = [], []
    i = j = 0
    while i < len(a_starts) and j < len(b_starts):
        if a_starts[i] <= b_starts[j]:
            starts.append(a_starts[i])
            ends.append(a_ends[i])
            i += 1
        else:
            starts.append(b_starts[j])
            ends.append(b_ends[j])
            j += 1
    starts.extend(a_starts[i:])
    ends.extend(a_ends[i:])
    starts.extend(b_starts[j:])
    ends.extend(b_ends[j:])
    return starts, ends


def _strength(data_class, raw, window):
    """``"strong"`` or ``"weak"`` for an accepted match."""
    if data_class not in CONTEXT_KEYWORDS:
        return "strong"
    if data_class == "pan" and raw[3].upper() in PAN_HOLDERS:
        return "strong"  # a valid holder-type character
    if data_class == "ifsc" and raw[:4].isupper():
        return "strong"  # real IFSCs are uppercase; lowercase shapes need context
    if not _HAS_LETTER_RE.search(window):
        return "weak"  # every keyword needs a letter; skip the scans for
        # digit-dense text (a CSV of account numbers, say) -- this guard
        # keeps per-match strength work constant and cheap
    for pattern in _KEYWORD_RES[data_class]:
        if pattern.search(window):
            return "strong"
    return "weak"


def detect(text, classes=None):
    """Accepted identifiers in ``text``, in priority order then left to right.

    ``classes`` optionally restricts the classes considered; the priority
    order of ``CLASSES`` is always respected. Any iterable of class names is
    accepted (it is normalised to a set once, so generators work); ``None``
    means every class, and an explicitly empty selection selects nothing.
    Digits from common Indic
    scripts and fullwidth forms are normalised before matching, and the
    ``@``-shaped classes (email, UPI) are skipped outright when the text
    contains no ``@`` -- a guard against quadratic regex backtracking on
    large ``@``-free inputs.
    """
    if not text:
        return []
    # Normalise once: `classes` may be any iterable, and iterating it twice
    # (once for the unknown-class check, once for the wanted set) silently
    # exhausted generators — a generator argument detected nothing, with no
    # error. One pass builds the set; the unknown-class check then reads
    # it. An explicitly empty selection selects nothing.
    try:
        wanted = set(classes) if classes is not None else set(CLASSES)
    except TypeError:
        raise TypeError("classes: must be an iterable of class names") from None
    unknown = sorted(wanted - set(CLASSES))
    if unknown:
        raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    text = normalize_digits(text)
    has_at = "@" in text
    merged_s: list = []  # accepted spans of fully processed classes
    merged_e: list = []
    pass_s: list = []  # accepted spans of the class currently being scanned
    pass_e: list = []
    found = []
    for data_class in CLASSES:
        if data_class not in wanted:
            continue
        if not has_at and data_class in ("email", "upi"):
            continue
        pass_s.clear()
        pass_e.clear()
        for match in REGEX[data_class].finditer(text):
            start, end = match.span()
            if _overlaps(merged_s, merged_e, start, end) or _overlaps(pass_s, pass_e, start, end):
                continue
            if not _valid_match(data_class, match.group()):
                continue
            pass_s.append(start)
            pass_e.append(end)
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
        if pass_s:
            merged_s, merged_e = _merge_spans(merged_s, merged_e, pass_s, pass_e)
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
