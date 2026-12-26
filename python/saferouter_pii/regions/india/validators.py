"""Check-digit and shape validators for Indian identifiers.

Every function is pure and dependency-free.  Only Aadhaar (Verhoeff),
payment cards (Luhn) and GSTIN (mod-36) have a public checksum used here.
All other validation is structural and does not prove an identifier was
ever issued or is active.
"""

import datetime
import re

from ...core.normalization import collapse_whitespace, strip_whitespace
from .patterns import INDIC_WORD_CLASS

GST_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# State / union-territory codes used in vehicle, driving-licence and CIN
# identifiers.  Both newer and legacy codes are accepted.
INDIAN_STATE_CODES = frozenset(
    (
        "AN", "AP", "AR", "AS", "BR", "CH", "CG", "DD", "DL", "DN",
        "GA", "GJ", "HR", "HP", "JK", "JH", "KA", "KL", "LA", "LD",
        "MH", "ML", "MN", "MP", "MZ", "NL", "OD", "OR", "PB", "PY",
        "RJ", "SK", "TN", "TR", "TS", "TG", "UK", "UP", "UT", "WB",
    )
)


def _current_year():
    return datetime.date.today().year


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
    # ASCII-only strip -- exactly what the JS side's ``/\D/g`` keeps (a JS
    # ``\d`` is [0-9] and nothing else). The two validators must not be
    # able to disagree on the same string: ``str.isdigit()`` would also
    # keep superscripts (², No category) and decimal digits outside
    # normalization's script ranges (Thai ๐, say), which the JS regex
    # strips. Unicode numerals reach this module already ASCII through
    # ``normalization.normalize_digits`` (``detect()`` applies it before
    # matching); a direct call with un-normalized numerals fails the same
    # way the JS validator fails them.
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

_GSTIN_SHAPE = re.compile(r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z][A-Z0-9][A-Z0-9]")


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
    if not _GSTIN_SHAPE.fullmatch(s):
        return False
    return gstin_check_char(s[:14]) == s[14]


# --- structural validators ----------------------------------------------

def pan_valid(value):
    """Structural PAN check (the last character's algorithm is not public)."""
    return bool(re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", str(value).upper()))


def ifsc_valid(value):
    """IFSC shape: four letters, a 0, six alphanumerics."""
    return bool(re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", str(value).upper()))


def passport_valid(value):
    """Indian passport shape: one letter followed by seven digits."""
    return bool(re.fullmatch(r"[A-Z][0-9]{7}", str(value).upper()))


def voter_id_valid(value):
    """EPIC / Voter ID shape: three letters followed by seven digits."""
    return bool(re.fullmatch(r"[A-Z]{3}[0-9]{7}", str(value).upper()))


def driving_licence_valid(value):
    """Indian driving licence shape with a valid state code and year.

    Standard Sarathi form: two-letter state code, two-digit RTO code,
    four-digit year of issue, seven-digit serial.  This is structural
    validation only; there is no public checksum.
    """
    s = re.sub(r"[^A-Za-z0-9]", "", str(value)).upper()
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[0-9]{4}[0-9]{7}", s):
        return False
    state = s[:2]
    year = int(s[4:8])
    return state in INDIAN_STATE_CODES and 1950 <= year <= _current_year() + 1


def cin_valid(value):
    """Corporate Identification Number (MCA) structural validation."""
    s = strip_whitespace(value).upper()
    if not re.fullmatch(r"[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}", s):
        return False
    state = s[6:8]
    year = int(s[8:12])
    return state in INDIAN_STATE_CODES and 1850 <= year <= _current_year() + 1


def llpin_valid(value):
    """LLP Identification Number shape: three letters, hyphen, four digits."""
    return bool(re.fullmatch(r"[A-Z]{3}-[0-9]{4}", strip_whitespace(value).upper()))


def tan_valid(value):
    """TAN shape: four letters, five digits, one letter."""
    return bool(re.fullmatch(r"[A-Z]{4}[0-9]{5}[A-Z]", str(value).upper()))


def din_valid(value):
    """Director Identification Number shape: eight digits."""
    return bool(re.fullmatch(r"[0-9]{8}", strip_whitespace(value)))


def iec_valid(value):
    """Import Export Code: ten digits, or a PAN-shaped alphanumeric code."""
    s = strip_whitespace(value).upper()
    return bool(re.fullmatch(r"(?:[0-9]{10}|[A-Z]{5}[0-9]{4}[A-Z])", s))


def utr_valid(value):
    """UTR / transaction reference shape: 12-22 alphanumerics containing a digit."""
    s = strip_whitespace(value).upper()
    if not re.fullmatch(r"[A-Z0-9]{12,22}", s):
        return False
    return any(ch in _ASCII_DIGITS for ch in s)


def _landline_digits(value):
    digits = _digits(value)
    if digits.startswith("91") and len(digits) in (12, 13):
        digits = digits[2:]
    if digits.startswith("0"):
        digits = digits[1:]
    return digits


def _landline_has_trunk_or_country_prefix(value):
    digits = _digits(value)
    if digits.startswith("0"):
        return True
    return digits.startswith("91") and len(digits) in (12, 13)


def landline_valid(value):
    """Indian landline number: ten-digit national number (STD + subscriber).

    Prefixless numbers beginning with 9 are treated as mobile-shaped rather
    than landline, so a formatted mobile such as ``987-654-3210`` is not
    stolen by the landline recognizer when generic phone context is present.
    """
    national = _landline_digits(value)
    if not re.fullmatch(r"[0-9]{10}", national):
        return False
    if national.startswith("9") and not _landline_has_trunk_or_country_prefix(value):
        return False
    return True


def pincode_valid(value):
    """Indian PIN code: six digits, first digit 1-8."""
    return bool(re.fullmatch(r"[1-8][0-9]{5}", strip_whitespace(value)))


_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def dob_valid(value):
    """True for a syntactically valid, plausible date of birth.

    Numeric dates are interpreted as DD/MM/YYYY (Indian convention) or
    YYYY-MM-DD (ISO).  Named-month forms like ``15 August 1990`` or
    ``August 15, 1990`` are also accepted.  The year must be 1900 or later
    and not in the future.
    """
    s = collapse_whitespace(value)
    if not s:
        return False
    day = month = year = None
    m = re.fullmatch(r"([0-9]{1,2})[/.-]([0-9]{1,2})[/.-]([0-9]{4})", s)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if m is None:
        m = re.fullmatch(r"([0-9]{4})[/.-]([0-9]{1,2})[/.-]([0-9]{1,2})", s)
        if m:
            year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if m is None:
        m = re.fullmatch(r"([0-9]{1,2})[ \t]+([A-Za-z]{3,9}),?[ \t]+([0-9]{4})", s)
        if m:
            day = int(m.group(1))
            month = _MONTHS.get(m.group(2).lower()[:3])
            year = int(m.group(3))
    if m is None:
        m = re.fullmatch(r"([A-Za-z]{3,9})[ \t]+([0-9]{1,2}),?[ \t]+([0-9]{4})", s)
        if m:
            month = _MONTHS.get(m.group(1).lower()[:3])
            day = int(m.group(2))
            year = int(m.group(3))
    if m is None or month is None or day is None or year is None:
        return False
    if not (1900 <= year <= _current_year()):
        return False
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    return True


def abha_valid(value):
    """ABHA / Health ID number shape.

    Accepts the official 14-digit grouping (2-4-4-4) and the legacy
    16-digit grouping (2-4-4-4-2) already shipped by this library.
    There is no public checksum for ABHA number.
    """
    s = strip_whitespace(value)
    return bool(
        re.fullmatch(
            r"(?:[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{2}|"
            r"[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4})",
            s,
        )
    )


def abha_address_valid(value):
    """ABHA address shape: local part @ abdm / sbx / ndhm."""
    s = strip_whitespace(value).lower()
    return bool(re.fullmatch(r"[a-z0-9._-]{2,64}@(?:abdm|sbx|ndhm)", s))


_LATIN_NAME_VALID_TOKEN = (
    r"(?:(?:Dr|Mr|Mrs|Ms|Miss|Prof|Shri|Smt|Sri|Kumari)\.|[A-Za-z]\.|[A-Za-z][A-Za-z'-]*)"
)
_INDIC_NAME_VALID_TOKEN = r"[" + INDIC_WORD_CLASS + r"]+"
_NAME_VALID_TOKEN = r"(?:" + _LATIN_NAME_VALID_TOKEN + r"|" + _INDIC_NAME_VALID_TOKEN + r")"
_NAME_VALID_RE = re.compile(
    _NAME_VALID_TOKEN + r"(?:[ \t]+" + _NAME_VALID_TOKEN + r"){1,3}"
)


def name_valid(value):
    """Heuristic person-name shape (two to four capitalised Latin/Indic words)."""
    s = collapse_whitespace(value)
    if not s or len(s) > 80:
        return False
    return bool(_NAME_VALID_RE.fullmatch(s))


_ADDRESS_CUE = re.compile(
    r"(?<![A-Za-z0-9_])(?:road|rd|street|st|lane|nagar|colony|sector|phase|"
    r"block|village|tehsil|district|taluk|apartments?|flats?|building|marg|"
    r"chowk|park|society|layout|extension|cross|residency|heights|enclave|"
    r"vihar)(?![A-Za-z0-9_])",
    re.IGNORECASE | re.ASCII,
)


def address_valid(value):
    """Heuristic residential-address shape (contains an address cue word)."""
    s = collapse_whitespace(value)
    if not (5 <= len(s) <= 240):
        return False
    if s[-1] in ".,;:!?":
        return False
    return bool(_ADDRESS_CUE.search(s))


# --- canonical forms ----------------------------------------------------

def canonicalize(data_class, raw):
    """The comparable form of a match (so two spellings yield one value)."""
    s = str(raw)
    if data_class in ("pan", "gstin", "ifsc", "passport", "voter_id", "cin",
                      "llpin", "tan", "iec", "utr"):
        return s.upper()
    if data_class == "driving_licence":
        return re.sub(r"[^A-Za-z0-9]", "", s).upper()
    if data_class in ("email", "upi", "abha_address"):
        return s.lower()
    if data_class in ("aadhaar", "mobile", "abha", "bank", "creditcard", "pincode", "din"):
        return _digits(s)
    if data_class == "mobile91":
        return _digits(re.sub(r"^\+91", "", s))
    if data_class == "landline":
        return _landline_digits(s)
    if data_class == "dob":
        return collapse_whitespace(s)
    if data_class in ("name", "address"):
        return collapse_whitespace(s).lower()
    return s
