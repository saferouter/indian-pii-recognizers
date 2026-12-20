"""Check-digit and shape validators for Indian identifiers.

Every function is pure and dependency-free. Shape-only classes (UPI IDs,
mobile numbers, ABHA, bank accounts) have no public check digit: their
regex is the whole test, and over-matching is the deliberate safe
direction.
"""

import re

GST_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# --- Verhoeff (Aadhaar) ---------------------------------------------------

_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)

_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)

_VERHOEFF_INV = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)


_ASCII_DIGITS = frozenset("0123456789")


def _digits(value):
    # ASCII-only strip — exactly what the JS side's ``/\D/g`` keeps (a JS
    # ``\d`` is [0-9] and nothing else). The two validators must not be
    # able to disagree on the same string: ``str.isdigit()`` would also
    # keep superscripts (², No category) and decimal digits outside
    # normalization's script ranges (Thai ๐, say), which the JS regex
    # strips. Unicode numerals reach this module already ASCII through
    # ``normalization.normalize_digits`` (``detect()`` applies it before
    # matching); a direct call with un-normalized numerals now fails the
    # same way the JS validator fails them.
    return "".join(ch for ch in str(value) if ch in _ASCII_DIGITS)


def verhoeff_valid(value):
    """True when ``value``'s digits pass the Verhoeff check (Aadhaar)."""
    digits = _digits(value)
    if not digits:
        return False
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_check_digit(prefix):
    """The check digit that makes ``prefix`` + it Verhoeff-valid."""
    digits = _digits(prefix)
    if not digits:
        raise ValueError("prefix has no digits")
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[(i + 1) % 8][int(ch)]]
    return str(_VERHOEFF_INV[c])


# --- Luhn (payment cards) ------------------------------------------------

def luhn_valid(value):
    """True when ``value``'s digits pass the Luhn check (cards)."""
    digits = _digits(value)
    if not digits:
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def luhn_check_digit(prefix):
    """The check digit that makes ``prefix`` + it Luhn-valid."""
    digits = _digits(prefix)
    if not digits:
        raise ValueError("prefix has no digits")
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - total % 10) % 10)


# --- GSTIN (mod-36 Luhn) -------------------------------------------------

_GSTIN_SHAPE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z][A-Z0-9][A-Z0-9]$")


def gstin_check_char(first14):
    """Check character for the first 14 characters of a GSTIN."""
    first14 = str(first14).upper()
    if len(first14) != 14 or any(ch not in GST_ALPHABET for ch in first14):
        raise ValueError("need 14 characters from 0-9A-Z")
    total = 0
    for i, ch in enumerate(first14):
        product = GST_ALPHABET.index(ch) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return GST_ALPHABET[(36 - total % 36) % 36]


def gstin_valid(value):
    """True when a GSTIN has the legal shape and a valid mod-36 check character."""
    s = str(value).upper()
    if not _GSTIN_SHAPE.match(s):
        return False
    return gstin_check_char(s[:14]) == s[14]


# --- shape-only helpers -------------------------------------------------

def pan_valid(value):
    """Structural PAN check (the last character's algorithm is not public)."""
    return bool(re.fullmatch(r"[A-Z]{5}\d{4}[A-Z]", str(value).upper()))


def ifsc_valid(value):
    """IFSC shape: four letters, a 0, six alphanumerics."""
    return bool(re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", str(value).upper()))


# --- canonical forms ----------------------------------------------------

def canonicalize(data_class, raw):
    """The comparable form of a match (so two spellings yield one value)."""
    s = str(raw)
    digits = lambda: re.sub(r"\D", "", s)
    if data_class in ("pan", "gstin", "ifsc"):
        return s.upper()
    if data_class in ("email", "upi"):
        return s.lower()
    if data_class in ("aadhaar", "mobile", "abha", "bank", "creditcard"):
        return digits()
    if data_class == "mobile91":
        return re.sub(r"\D", "", re.sub(r"^\+91", "", s))
    return s
