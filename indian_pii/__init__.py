"""Detection and check-digit validation for Indian personal identifiers.

Pure standard library. Optional Presidio integration in
``indian_pii.presidio``.
"""

from .detect import Identifier, count_matches, detect, redact
from .patterns import (
    CLASSES,
    CONTEXT_KEYWORDS,
    CONTEXT_REQUIRED,
    CONTEXT_WINDOW,
    PLACEHOLDERS,
    REGEX,
)
from .recognizers import (
    CHECKSUM_CLASSES,
    RECOGNIZERS,
    RECOGNIZER_BY_CLASS,
    VALIDATORS,
)
from .taxonomy import (
    ENTITY_DEFINITIONS,
    ENTITY_TAXONOMY,
    ENTITY_TYPES,
    entity_type_for,
)
from .validators import (
    abha_address_valid,
    abha_valid,
    address_valid,
    canonicalize,
    cin_valid,
    din_valid,
    dob_valid,
    driving_licence_valid,
    gstin_check_char,
    gstin_valid,
    iec_valid,
    ifsc_valid,
    landline_valid,
    llpin_valid,
    luhn_check_digit,
    luhn_valid,
    name_valid,
    pan_valid,
    passport_valid,
    pincode_valid,
    tan_valid,
    utr_valid,
    verhoeff_check_digit,
    verhoeff_valid,
    voter_id_valid,
)

__version__ = "0.3.0"

__all__ = [
    "CLASSES",
    "CONTEXT_KEYWORDS",
    "CONTEXT_REQUIRED",
    "CONTEXT_WINDOW",
    "PLACEHOLDERS",
    "REGEX",
    "CHECKSUM_CLASSES",
    "RECOGNIZERS",
    "RECOGNIZER_BY_CLASS",
    "VALIDATORS",
    "ENTITY_DEFINITIONS",
    "ENTITY_TAXONOMY",
    "ENTITY_TYPES",
    "Identifier",
    "detect",
    "count_matches",
    "redact",
    "canonicalize",
    "entity_type_for",
    "verhoeff_valid",
    "verhoeff_check_digit",
    "luhn_valid",
    "luhn_check_digit",
    "gstin_valid",
    "gstin_check_char",
    "pan_valid",
    "ifsc_valid",
    "passport_valid",
    "voter_id_valid",
    "driving_licence_valid",
    "cin_valid",
    "llpin_valid",
    "tan_valid",
    "din_valid",
    "iec_valid",
    "utr_valid",
    "landline_valid",
    "pincode_valid",
    "dob_valid",
    "abha_valid",
    "abha_address_valid",
    "name_valid",
    "address_valid",
]
