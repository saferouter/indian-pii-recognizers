"""Indian identifier recognizers.

All pre-existing Indian recognizers are preserved with their shapes,
validators, context rules, priority relative ordering and placeholders.
"""

import re

from ...core.context import has_keyword_match
from ...core.digit_runs import candidate_spans
from ...core.normalization import collapse_whitespace
from ...registry import RecognizerSpec, register_recognizer
from . import validators as _v
from .patterns import (
    CLASSES as _OLD_CLASSES,
    CONTEXT_KEYWORDS,
    CONTEXT_REQUIRED,
    CONTEXT_WINDOW,
    DOCUMENTATION_CONTEXT,
    INVALID_FALLBACK_CONTEXT,
    NEGATIVE_CONTEXT,
    PAN_HOLDERS,
    PLACEHOLDERS,
    REGEX,
)

_INDIA_SPECS = (
    ("aadhaar", "IN_AADHAAR", "identity", "high", 100, "Aadhaar UID (Verhoeff checked)"),
    ("gstin", "IN_GSTIN", "tax_business", "medium", 110, "GST identification number (mod-36 checked)"),
    ("iec", "IN_IEC", "tax_business", "medium", 120, "Import Export Code (context required)"),
    ("pan", "IN_PAN", "tax_business", "high", 130, "Permanent Account Number"),
    ("abha_address", "IN_ABHA_ADDRESS", "healthcare", "high", 140, "ABHA address (name@abdm / @sbx)"),
    ("upi", "IN_UPI", "financial", "high", 150, "UPI ID / VPA"),
    ("landline", "IN_LANDLINE", "contact", "medium", 160, "Indian landline number (context required)"),
    ("mobile91", "IN_MOBILE91", "contact", "medium", 170, "+91-prefixed Indian mobile number"),
    ("mobile", "IN_MOBILE", "contact", "medium", 180, "Bare Indian mobile number"),
    ("abha", "IN_ABHA", "healthcare", "high", 190, "ABHA / Health ID number"),
    ("ifsc", "IN_IFSC", "financial", "medium", 200, "IFSC bank branch code"),
    ("passport", "IN_PASSPORT", "identity", "high", 210, "Indian passport number"),
    ("voter_id", "IN_VOTER_ID", "identity", "high", 220, "Voter ID / EPIC number"),
    ("driving_licence", "IN_DRIVING_LICENCE", "identity", "high", 230, "Indian driving licence number"),
    ("cin", "IN_CIN", "tax_business", "medium", 240, "Corporate Identification Number (MCA)"),
    ("llpin", "IN_LLPIN", "tax_business", "medium", 250, "LLP Identification Number (MCA)"),
    ("tan", "IN_TAN", "tax_business", "medium", 260, "Tax Deduction and Collection Account Number"),
    ("din", "IN_DIN", "tax_business", "medium", 270, "Director Identification Number (context required)"),
    ("address", "IN_ADDRESS", "personal", "high", 290, "Indian residential address (heuristic, context required)"),
    ("pincode", "IN_PINCODE", "personal", "low", 300, "Indian postal PIN code (context required)"),
    ("name", "IN_NAME", "personal", "medium", 310, "Indian person name (heuristic, context required)"),
    ("utr", "IN_UTR", "financial", "high", 320, "Financial transaction reference / UTR (context required)"),
    ("bank", "IN_BANK", "financial", "high", 900, "Indian bank account number"),
)

_VALIDATORS = {
    "aadhaar": _v.verhoeff_valid,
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
    "name": _v.name_valid,
    "address": _v.address_valid,
}

_CHECKSUM = frozenset(("aadhaar", "gstin"))


def _pan_strength(raw, window):
    if len(raw) >= 4 and raw[3].upper() in PAN_HOLDERS:
        return "strong"
    if has_keyword_match(CONTEXT_KEYWORDS["pan"], window):
        return "strong"
    return "weak"


def _ifsc_strength(raw, window):
    if raw[:4] == raw[:4].upper():
        return "strong"
    if has_keyword_match(CONTEXT_KEYWORDS["ifsc"], window):
        return "strong"
    return "weak"


def _bank_disqualified(raw, window, preceding, recognizer_id):
    if recognizer_id != "bank":
        return False
    if has_keyword_match(CONTEXT_KEYWORDS["bank"], window):
        return False
    if (
        REGEX["aadhaar"].fullmatch(raw)
        and not _v.verhoeff_valid(raw)
        and has_keyword_match(INVALID_FALLBACK_CONTEXT["aadhaar"], window)
    ):
        return True
    if (
        REGEX["creditcard"].fullmatch(raw)
        and not _v.luhn_valid(raw)
        and has_keyword_match(INVALID_FALLBACK_CONTEXT["creditcard"], window)
    ):
        return True
    return False


def _canonicalizer(class_id):
    return lambda raw: _v.canonicalize(class_id, raw)


# Digit-run identifiers whose regex deliberately over-matches the whole run
# (see core/digit_runs.py): the narrow_fn hook re-finds the identifier inside
# the run so a trailing glued number (expiry, CVV, issue year) neither hides
# the identifier nor becomes part of it.
def _narrow_fixed_length(raw, match, min_length, max_length, validate, longest_first=False):
    for start, end, _count in candidate_spans(
        raw, 0, min_length, max_length, longest_first
    ):
        text = match["text"][match["start"] + start : match["start"] + end]
        if validate(text):
            return {"start": match["start"] + start, "end": match["start"] + end}
    return None


_NARROW = {
    "aadhaar": lambda raw, match: _narrow_fixed_length(
        raw, match, 12, 12, _v.verhoeff_valid
    ),
    # The 16-digit legacy ABHA form subsumes its 14-digit prefix, so the
    # longest valid form wins.
    "abha": lambda raw, match: _narrow_fixed_length(
        raw, match, 14, 16, _v.abha_valid, longest_first=True
    ),
    # Bare mobiles have no validator hook; the shape (10 digits, [6-9]
    # start) is pinned by the regex and the count by the narrow range.
    "mobile": lambda raw, match: _narrow_fixed_length(
        raw, match, 10, 10, lambda text: True
    ),
}


def _narrow_mobile91(raw, match, options=None):
    # The +91 prefix is part of the match; the 10 mobile digits after it are
    # found inside the run (exactly one candidate has that count).
    prefix = re.match(r"\+91(?:-|\s)?", raw)
    prefix_end = prefix.end() if prefix else 0
    candidates = candidate_spans(raw, prefix_end, 10, 10)
    if not candidates:
        return None
    return {"start": match["start"], "end": match["start"] + candidates[0][1]}


def _register():
    for class_id, entity_type, category, sensitivity, priority, description in _INDIA_SPECS:
        kwargs = dict(
            id=class_id,
            entity_type=entity_type,
            category=category,
            region="IN",
            countries=("IN",),
            sensitivity=sensitivity,
            description=description,
            regex=REGEX[class_id],
            placeholder=PLACEHOLDERS[class_id],
            priority=priority,
            checksum_validated=class_id in _CHECKSUM,
            context_required=class_id in CONTEXT_REQUIRED,
            context_keywords=tuple(CONTEXT_KEYWORDS.get(class_id, ())),
            negative_context=tuple(NEGATIVE_CONTEXT.get(class_id, ())),
            validator=_VALIDATORS.get(class_id),
            canonicalizer=_canonicalizer(class_id),
        )
        if class_id in ("upi", "abha_address"):
            kwargs["requires_at"] = True
        if class_id in ("gstin", "iec", "cin", "llpin", "tan"):
            kwargs["is_business_identifier"] = True
        if class_id == "ifsc":
            kwargs["negative_exempt"] = lambda raw: raw[:4] == raw[:4].upper()
        if class_id == "pan":
            kwargs["documentation_context"] = tuple(DOCUMENTATION_CONTEXT.get("pan", ()))
            kwargs["documentation_predicate"] = (
                lambda raw: len(raw) >= 4 and raw[3].upper() not in PAN_HOLDERS
            )
            kwargs["strength_fn"] = _pan_strength
        if class_id == "ifsc":
            kwargs["strength_fn"] = _ifsc_strength
        if class_id == "bank":
            kwargs["disqualified_if"] = _bank_disqualified
        if class_id in _NARROW:
            kwargs["narrow_fn"] = _NARROW[class_id]
        if class_id == "mobile91":
            kwargs["narrow_fn"] = _narrow_mobile91
        register_recognizer(RecognizerSpec(**kwargs))


_register()
