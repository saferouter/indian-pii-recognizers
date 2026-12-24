"""Span-claiming detection over the identifier classes."""

import bisect
from dataclasses import dataclass

from .patterns import (
    CLASSES,
    CONTEXT_REQUIRED,
    CONTEXT_WINDOW,
    NEGATIVE_CONTEXT,
    NEGATIVE_CONTEXT_LOOKBEHIND,
    PLACEHOLDERS,
    REGEX,
)
from .recognizers import (
    RECOGNIZER_BY_CLASS,
    classify_strength,
    has_context,
    is_disqualified,
)
from .taxonomy import ENTITY_TAXONOMY
from .validators import canonicalize  # re-exported public helper

from .normalization import normalize_digits  # shared module; re-exported here

# `normalize_digits` historically lived in this module; it moved to
# normalization.py so the Presidio path normalises identically. The
# re-export keeps existing
# `from indian_pii.detect import normalize_digits` imports working.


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
        """True when a check digit (not just the shape) accepted the match.

        A property of the string: the digits are self-consistent. It is
        not registry lookup and says nothing about issuance — see the
        README's "Match strength" for the exact wording to reuse in
        customer-facing copy.
        """
        return RECOGNIZER_BY_CLASS[self.data_class].checksum_validated

    @property
    def entity_type(self):
        """Normalised taxonomy entity type, e.g. ``IN_PAN``."""
        return ENTITY_TAXONOMY[self.data_class].entity_type

    @property
    def category(self):
        """Taxonomy category, e.g. ``identity`` or ``financial``."""
        return ENTITY_TAXONOMY[self.data_class].category

    def __str__(self):
        return f"{self.data_class}: {self.text}"


def _valid_match(data_class, raw):
    return RECOGNIZER_BY_CLASS[data_class].validate(raw)


def _strength(data_class, raw, window, keywords=None):
    return classify_strength(data_class, raw, window, keywords)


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


def _detect(text, classes=None, context_keywords=None):
    """Internal detection implementation with optional per-class context overrides.

    ``context_keywords`` is a mapping of class name to an iterable of keywords
    used by the optional Presidio adapter. It replaces the shared keyword list
    for those classes in this call only; ``None`` leaves the shared defaults
    untouched. Public ``detect`` does not expose this hook, keeping the
    Python / JavaScript contract unchanged.
    """
    if not isinstance(text, str) or not text:
        return []
    # Normalise once: `classes` may be any iterable, and iterating it twice
    # (once for the unknown-class check, once for the wanted set) silently
    # exhausted generators — a generator argument detected nothing, with no
    # error. One pass builds the set; the unknown-class check then reads
    # it. A bare string is a single class name, matching the JS API. An
    # explicitly empty selection selects nothing.
    if isinstance(classes, str):
        wanted = {classes}
    else:
        try:
            wanted = set(classes) if classes is not None else set(CLASSES)
        except TypeError:
            raise TypeError("classes: must be an iterable of class names") from None
    unknown = sorted(str(name) for name in wanted if name not in CLASSES)
    if unknown:
        raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    overrides = context_keywords or {}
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
        if not has_at and data_class in ("email", "upi", "abha_address"):
            continue
        pass_s.clear()
        pass_e.clear()
        context_required = data_class in CONTEXT_REQUIRED
        keywords = overrides[data_class] if data_class in overrides else None
        for match in REGEX[data_class].finditer(text):
            start, end = match.span()
            if _overlaps(merged_s, merged_e, start, end) or _overlaps(pass_s, pass_e, start, end):
                continue
            raw = match.group()
            if not _valid_match(data_class, raw):
                continue
            window = text[max(0, start - CONTEXT_WINDOW) : min(len(text), end + CONTEXT_WINDOW)]
            if context_required and not has_context(data_class, window, keywords):
                continue
            preceding = (
                text[max(0, start - NEGATIVE_CONTEXT_LOOKBEHIND) : start]
                if data_class in NEGATIVE_CONTEXT
                else None
            )
            if is_disqualified(data_class, raw, window, keywords, preceding):
                continue
            pass_s.append(start)
            pass_e.append(end)
            found.append(
                Identifier(
                    start,
                    end,
                    raw,
                    data_class,
                    _strength(data_class, raw, window, keywords),
                )
            )
        if pass_s:
            merged_s, merged_e = _merge_spans(merged_s, merged_e, pass_s, pass_e)
    return sorted(found, key=lambda i: i.start)


def detect(text, classes=None):
    """Accepted identifiers in ``text``, in priority order then left to right.

    ``classes`` optionally restricts the classes considered; the priority
    order of ``CLASSES`` is always respected. A bare class name or any
    iterable of class names is accepted (iterables are normalised to a set
    once, so generators work); ``None`` means every class, and an explicitly
    empty selection selects nothing. Digits from common Indic
    scripts and fullwidth forms are normalised before matching, and the
    ``@``-shaped classes (email, UPI) are skipped outright when the text
    contains no ``@`` -- a guard against quadratic regex backtracking on
    large ``@``-free inputs.
    """
    return _detect(text, classes=classes)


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
