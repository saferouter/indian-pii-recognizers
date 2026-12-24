"""Recognizer registry: validation, context and strength metadata per class."""

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Dict, Optional, Tuple

from . import validators as _v
from .normalization import WHITESPACE_CLASS, collapse_whitespace
from .patterns import (
    CLASSES,
    CONTEXT_KEYWORDS,
    CONTEXT_REQUIRED,
    CONTEXT_WINDOW,
    PAN_HOLDERS,
    PLACEHOLDERS,
    REGEX,
)
from .taxonomy import ENTITY_TAXONOMY


@dataclass(frozen=True)
class RecognizerSpec:
    """Self-contained definition of one identifier recognizer."""

    data_class: str
    entity_type: str
    category: str
    regex: object
    validator: Optional[Callable[[str], bool]]
    context_keywords: Tuple[str, ...]
    context_required: bool
    checksum_validated: bool
    placeholder: str

    def validate(self, raw):
        if self.validator is None:
            return True
        return bool(self.validator(raw))


VALIDATORS = {
    "aadhaar": _v.verhoeff_valid,
    "creditcard": _v.luhn_valid,
    "gstin": _v.gstin_valid,
    "ifsc": _v.ifsc_valid,
    "pan": _v.pan_valid,
    "abha": _v.abha_valid,
    "abha_address": _v.abha_address_valid,
    "passport": _v.passport_valid,
    "voter_id": _v.voter_id_valid,
    "driving_licence": _v.driving_licence_valid,
    "cin": _v.cin_valid,
    "llpin": _v.llpin_valid,
    "tan": _v.tan_valid,
    "din": _v.din_valid,
    "iec": _v.iec_valid,
    "utr": _v.utr_valid,
    "landline": _v.landline_valid,
    "pincode": _v.pincode_valid,
    "dob": _v.dob_valid,
    "name": _v.name_valid,
    "address": _v.address_valid,
}

CHECKSUM_CLASSES = frozenset(("aadhaar", "creditcard", "gstin"))

RECOGNIZERS: Tuple[RecognizerSpec, ...] = tuple(
    RecognizerSpec(
        data_class=data_class,
        entity_type=ENTITY_TAXONOMY[data_class].entity_type,
        category=ENTITY_TAXONOMY[data_class].category,
        regex=REGEX[data_class],
        validator=VALIDATORS.get(data_class),
        context_keywords=tuple(CONTEXT_KEYWORDS.get(data_class, ())),
        context_required=data_class in CONTEXT_REQUIRED,
        checksum_validated=data_class in CHECKSUM_CLASSES,
        placeholder=PLACEHOLDERS[data_class],
    )
    for data_class in CLASSES
)

RECOGNIZER_BY_CLASS: Dict[str, RecognizerSpec] = {
    spec.data_class: spec for spec in RECOGNIZERS
}

# Context matching uses explicit character boundaries (rather than \b) so
# Devanagari keywords behave identically in Python and JavaScript.
_KEYWORD_BOUNDARY_CLASS = "A-Za-z0-9_\u0900-\u097F"
_HAS_LETTER_RE = re.compile(r"[A-Za-z\u0900-\u097F]")


def _normalize_keyword(word):
    if not isinstance(word, str):
        raise TypeError("context keywords must be strings")
    normalized = collapse_whitespace(word)
    if not normalized:
        raise ValueError("context keywords must be non-empty strings")
    return normalized


@lru_cache(maxsize=256)
def _keyword_patterns(words):
    out = []
    for word in words:
        body = (WHITESPACE_CLASS + "+").join(
            re.escape(part) for part in word.split(" ")
        )
        out.append(
            re.compile(
                r"(?<![" + _KEYWORD_BOUNDARY_CLASS + r"])" + body + r"(?![" + _KEYWORD_BOUNDARY_CLASS + r"])",
                re.IGNORECASE | re.ASCII,
            )
        )
    return tuple(out)


def compile_context_keywords(words):
    """Compile a sequence of context keywords into reusable patterns.

    Whitespace around keywords is trimmed and internal whitespace runs are
    normalised. Empty keywords and non-string values are rejected rather
    than silently producing an empty regex.
    """
    if isinstance(words, str):
        raise TypeError("context keywords must be an iterable of strings, not a string")
    try:
        normalized = tuple(_normalize_keyword(word) for word in words)
    except TypeError:
        raise TypeError("context keywords must be an iterable of strings") from None
    return _keyword_patterns(normalized)


_KEYWORD_RES = {
    data_class: compile_context_keywords(words)
    for data_class, words in CONTEXT_KEYWORDS.items()
}


def context_keywords(data_class):
    """Return the configured context keywords for a class."""
    return tuple(CONTEXT_KEYWORDS.get(data_class, ()))


def has_context(data_class, window, keywords=None):
    """True when a context keyword for ``data_class`` appears in ``window``.

    ``keywords`` optionally supplies a per-call keyword sequence (used by
    integrations such as the Presidio adapter); it replaces the shared
    defaults for this check without mutating them. An empty sequence
    disables context matching.
    """
    if not window or not _HAS_LETTER_RE.search(window):
        return False
    if keywords is None:
        if data_class not in _KEYWORD_RES:
            return False
        patterns = _KEYWORD_RES[data_class]
    else:
        patterns = compile_context_keywords(keywords)
    for pattern in patterns:
        if pattern.search(window):
            return True
    return False


def classify_strength(data_class, raw, window, keywords=None):
    """``"strong"`` or ``"weak"`` for an accepted match.

    ``keywords`` optionally replaces the shared context keywords for one
    call, mirroring ``has_context`` and the Presidio adapter's per-call
    configuration. Default detection behaviour is unchanged.
    """
    if data_class not in CONTEXT_KEYWORDS:
        return "strong"
    if data_class == "pan" and len(raw) >= 4 and raw[3].upper() in PAN_HOLDERS:
        return "strong"
    if data_class == "ifsc" and raw[:4] == raw[:4].upper():
        return "strong"
    if has_context(data_class, window, keywords):
        return "strong"
    return "weak"


# Re-exported so existing imports from detect keep working.
__all__ = [
    "CHECKSUM_CLASSES",
    "CONTEXT_KEYWORDS",
    "CONTEXT_REQUIRED",
    "CONTEXT_WINDOW",
    "RECOGNIZERS",
    "RECOGNIZER_BY_CLASS",
    "RecognizerSpec",
    "VALIDATORS",
    "classify_strength",
    "compile_context_keywords",
    "context_keywords",
    "has_context",
]
