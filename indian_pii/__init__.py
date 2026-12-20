"""Detection and check-digit validation for Indian personal identifiers.

Pure standard library. Optional Presidio integration in
``indian_pii.presidio``.
"""

from .detect import Identifier, count_matches, detect, redact
from .patterns import CLASSES, PLACEHOLDERS, REGEX
from .validators import (
    canonicalize,
    gstin_check_char,
    gstin_valid,
    ifsc_valid,
    luhn_check_digit,
    luhn_valid,
    pan_valid,
    verhoeff_check_digit,
    verhoeff_valid,
)

__version__ = "0.1.1"

__all__ = [
    "CLASSES",
    "PLACEHOLDERS",
    "REGEX",
    "Identifier",
    "detect",
    "count_matches",
    "redact",
    "canonicalize",
    "verhoeff_valid",
    "verhoeff_check_digit",
    "luhn_valid",
    "luhn_check_digit",
    "gstin_valid",
    "gstin_check_char",
    "pan_valid",
    "ifsc_valid",
]
