"""Span-claiming detection over the identifier classes."""

from dataclasses import dataclass

from .patterns import CLASSES, PLACEHOLDERS, REGEX
from .validators import canonicalize, gstin_valid, luhn_valid, verhoeff_valid


@dataclass(frozen=True)
class Identifier:
    """One accepted match."""

    start: int
    end: int
    text: str
    data_class: str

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


def detect(text, classes=None):
    """Accepted identifiers in ``text``, in priority order then left to right.

    ``classes`` optionally restricts the classes considered; the priority
    order of ``CLASSES`` is always respected.
    """
    if not text:
        return []
    if classes:
        unknown = sorted(set(classes) - set(CLASSES))
        if unknown:
            raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    wanted = set(classes) if classes else set(CLASSES)
    claimed = []
    found = []
    for data_class in CLASSES:
        if data_class not in wanted:
            continue
        for match in REGEX[data_class].finditer(text):
            start, end = match.span()
            if any(start < c_end and end > c_start for c_start, c_end in claimed):
                continue
            if not _valid_match(data_class, match.group()):
                continue
            claimed.append((start, end))
            found.append(Identifier(start, end, match.group(), data_class))
    return sorted(found, key=lambda i: i.start)


def count_matches(text):
    """Per-class counts and the total, without rewriting anything."""
    found = detect(text)
    counts = {}
    for ident in found:
        counts[ident.data_class] = counts.get(ident.data_class, 0) + 1
    return {"counts": counts, "total": len(found)}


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
