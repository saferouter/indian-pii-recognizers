"""Singapore identifier recognizers.

Checksum-backed rules are implemented for NRIC/FIN and UEN.  Phone,
passport and bank-account rules are shape/context based where no public
checksum exists, and are labelled accordingly in their metadata.
"""

import datetime
import re

from ...core.context import has_keyword_match
from ...core.digit_runs import candidate_spans
from ...core.normalization import ascii_digits
from ...registry import RecognizerSpec, register_recognizer

_NRIC_FIN = re.compile(
    r"(?<![A-Za-z0-9])[STFGMstfgm][0-9]{7}[A-Za-z](?![A-Za-z0-9])"
)
_UEN = re.compile(
    r"(?<![A-Za-z0-9])(?:[0-9]{8}[A-Za-z]|[0-9]{9}[A-Za-z]"
    r"|[RSTrst][0-9]{2}[A-Za-z]{2}[0-9]{4}[A-Za-z])(?![A-Za-z0-9])"
)
_SG_PHONE = re.compile(
    r"(?<![A-Za-z0-9])(?:\+65[ -]?)?(?:6[0-9]{3}|[89][0-9]{3})[ -]?[0-9]{4}"
    r"(?:(?:-| )?[0-9])*(?![ -]?[0-9])(?![A-Za-z0-9])"
)


def _narrow_sg_phone(raw, match, options=None):
    # The regex consumes the whole digit run after the (+65) prefix so a
    # trailing glued number (a reference, another phone) cannot hide the
    # number; narrow_fn re-finds the 8-digit phone inside the run.
    prefix = re.match(r"\+65[ -]?", raw)
    prefix_end = prefix.end() if prefix else 0
    for _start, end, _count in candidate_spans(raw, prefix_end, 8, 8):
        text = match["text"][match["start"] : match["start"] + end]
        if sg_phone_valid(text):
            return {"start": match["start"], "end": match["start"] + end}
    return None
_SG_PASSPORT = re.compile(
    r"(?<![A-Za-z0-9])[EKek][0-9]{7}[A-Za-z](?![A-Za-z0-9])"
)
_SG_BANK = re.compile(
    r"(?<![A-Za-z0-9])(?<![0-9][ -])[0-9]{9,12}(?![A-Za-z0-9])(?![ -]?[0-9])"
)

_NRIC_WEIGHTS = (2, 7, 6, 5, 4, 3, 2)
_NRIC_TABLES = {
    "S": ("JZIHGFEDCBA", 0),
    "T": ("JZIHGFEDCBA", 4),
    "F": ("XWUTRQPNMLK", 0),
    "G": ("XWUTRQPNMLK", 4),
    "M": ("KLJNPQRTUWX", 3),
}
_UEN_BUSINESS_WEIGHTS = (10, 4, 9, 3, 8, 2, 7, 1)
_UEN_LOCAL_WEIGHTS = (10, 8, 6, 4, 9, 7, 5, 3, 1)
_UEN_OTHER_WEIGHTS = (4, 3, 5, 3, 10, 2, 2, 5, 7)
_UEN_OTHER_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWX0123456789"
_UEN_OTHER_ENTITY_TYPES = frozenset((
    "CC", "CD", "CH", "CL", "CM", "CP", "CS", "CX", "DP", "FB", "FC",
    "FM", "FN", "GA", "GB", "GS", "HS", "LL", "LP", "MB", "MC", "MD",
    "MH", "MM", "MQ", "NB", "NR", "PA", "PB", "PF", "RF", "RP", "SM",
    "SS", "TC", "TU", "VH", "XL", "VC",
))


def nric_checksum_letter(prefix, digits):
    """Return the check letter for a Singapore NRIC/FIN prefix and 7 digits."""
    prefix = prefix.upper()
    if prefix not in _NRIC_TABLES:
        raise ValueError("unknown NRIC/FIN prefix")
    digits = str(digits)
    if len(digits) != 7 or not digits.isdigit():
        raise ValueError("NRIC/FIN needs seven digits")
    total = sum(int(d) * w for d, w in zip(digits, _NRIC_WEIGHTS))
    table, offset = _NRIC_TABLES[prefix]
    remainder = (total + offset) % 11
    if prefix == "M":
        remainder = 10 - remainder
    return table[remainder]


def nric_valid(value):
    """Validate a Singapore NRIC (S/T) or FIN (F/G/M) including check letter."""
    s = str(value).strip().upper()
    if not re.fullmatch(r"[STFGM][0-9]{7}[A-Z]", s):
        return False
    try:
        return nric_checksum_letter(s[0], s[1:8]) == s[8]
    except ValueError:
        return False


def uen_checksum_letter(body):
    """Return the check letter for the 8- or 9-character UEN body."""
    body = str(body).strip().upper()
    if len(body) == 8 and body.isdigit():
        total = sum(int(d) * w for d, w in zip(body, _UEN_BUSINESS_WEIGHTS))
        return "XMKECAWLJDB"[total % 11]
    if len(body) == 9 and body.isdigit():
        total = sum(int(d) * w for d, w in zip(body, _UEN_LOCAL_WEIGHTS))
        return "ZKCMDNERGWH"[total % 11]
    if len(body) == 9 and body[0] in "RST":
        try:
            total = sum(
                _UEN_OTHER_ALPHABET.index(ch) * w
                for ch, w in zip(body, _UEN_OTHER_WEIGHTS)
            )
        except ValueError:
            raise ValueError("unsupported character in UEN") from None
        return _UEN_OTHER_ALPHABET[(total - 5) % 11]
    raise ValueError("unsupported UEN body")


def uen_valid(value):
    """Validate a Singapore UEN in ROB, ROC or R/S/T entity formats."""
    s = re.sub(r"\s+", "", str(value)).upper()
    # Business (ROB): eight digits + check letter (length 9).
    if len(s) == 9 and s[:8].isdigit() and s[8].isalpha():
        return uen_checksum_letter(s[:8]) == s[8]
    if len(s) == 10:
        # Local company (ROC): YYYY + 5 digits + check letter.
        if s[:9].isdigit() and s[9].isalpha():
            year = int(s[:4])
            if not (1800 <= year <= datetime.date.today().year + 1):
                return False
            return uen_checksum_letter(s[:9]) == s[9]
        # R/S/T entity UENs: century letter + YY + entity type + 4 digits + check.
        if (s[0] in "RST" and s[1:3].isdigit() and s[3:5].isalpha()
                and s[5:9].isdigit() and s[9].isalpha()):
            if s[3:5] not in _UEN_OTHER_ENTITY_TYPES:
                return False
            if s[0] == "T" and int(s[1:3]) > datetime.date.today().year % 100:
                return False
            return uen_checksum_letter(s[:9]) == s[9]
        return False
    return False


def _sg_phone_digits(raw):
    digits = ascii_digits(raw)
    if digits.startswith("65") and len(digits) == 10:
        return digits[2:]
    return digits


def sg_phone_valid(value):
    digits = ascii_digits(value)
    if digits.startswith("65") and len(digits) == 10:
        digits = digits[2:]
    return len(digits) == 8 and digits[0] in "689"


def sg_phone_allowed(raw, window, _preceding=None, _recognizer_id=None):
    """Reject a bare 8-digit SG number unless phone context is nearby."""
    if str(raw).strip().startswith("+"):
        return False
    keywords = (
        "phone", "call", "mobile", "cell", "tel", "telephone",
        "contact", "whatsapp", "text", "fax", "hp", "handphone",
    )
    return not has_keyword_match(keywords, window)


def sg_phone_strength(raw, window):
    if str(raw).strip().startswith("+65"):
        return "strong"
    keywords = (
        "phone", "call", "mobile", "cell", "tel", "telephone",
        "contact", "whatsapp", "text", "fax", "hp", "handphone",
    )
    return "strong" if has_keyword_match(keywords, window) else "weak"


def sg_passport_valid(value):
    return bool(re.fullmatch(r"[EK][0-9]{7}[A-Z]", str(value).strip().upper()))


def sg_bank_account_valid(value):
    return bool(re.fullmatch(r"[0-9]{9,12}", str(value).strip()))


_NEGATIVE = ("order", "tracking", "reference", "timestamp", "sku", "batch", "ticket", "log")

register_recognizer(RecognizerSpec(
    id="nric",
    entity_type="SG_NRIC",
    category="identity",
    region="SG",
    countries=("SG",),
    sensitivity="high",
    description="Singapore NRIC (S/T series, checksum validated)",
    regex=_NRIC_FIN,
    placeholder="<SG_NRIC>",
    priority=410,
    checksum_validated=True,
    validator=lambda raw: nric_valid(raw) and raw[:1].upper() in "ST",
    canonicalizer=lambda raw: str(raw).strip().upper(),
))

register_recognizer(RecognizerSpec(
    id="fin",
    entity_type="SG_FIN",
    category="identity",
    region="SG",
    countries=("SG",),
    sensitivity="high",
    description="Singapore FIN (F/G/M series, checksum validated)",
    regex=_NRIC_FIN,
    placeholder="<SG_FIN>",
    priority=412,
    checksum_validated=True,
    validator=lambda raw: nric_valid(raw) and raw[:1].upper() in "FGM",
    canonicalizer=lambda raw: str(raw).strip().upper(),
))

register_recognizer(RecognizerSpec(
    id="uen",
    entity_type="SG_UEN",
    category="tax_business",
    region="SG",
    countries=("SG",),
    sensitivity="medium",
    description="Singapore Unique Entity Number (business/entity identifier, checksum validated)",
    regex=_UEN,
    placeholder="<SG_UEN>",
    priority=414,
    checksum_validated=True,
    is_business_identifier=True,
    validator=uen_valid,
    canonicalizer=lambda raw: re.sub(r"\s+", "", str(raw)).upper(),
))

register_recognizer(RecognizerSpec(
    id="sg_phone",
    entity_type="SG_PHONE",
    category="contact",
    region="SG",
    countries=("SG",),
    sensitivity="medium",
    description="Singapore phone number (+65 or bare 6/8/9 prefix, context required for bare)",
    regex=_SG_PHONE,
    placeholder="<SG_PHONE>",
    priority=95,
    context_keywords=(
        "phone", "call", "mobile", "cell", "tel", "telephone",
        "contact", "whatsapp", "text", "fax", "hp", "handphone",
    ),
    negative_context=_NEGATIVE,
    negative_exempt=lambda raw: str(raw).strip().startswith("+65"),
    disqualified_if=sg_phone_allowed,
    validator=sg_phone_valid,
    canonicalizer=_sg_phone_digits,
    strength_fn=sg_phone_strength,
    narrow_fn=_narrow_sg_phone,
))

register_recognizer(RecognizerSpec(
    id="sg_passport",
    entity_type="SG_PASSPORT",
    category="identity",
    region="SG",
    countries=("SG",),
    sensitivity="high",
    description="Singapore passport number (E/K prefix; format only, context required)",
    regex=_SG_PASSPORT,
    placeholder="<SG_PASSPORT>",
    priority=440,
    context_required=True,
    context_keywords=(
        "passport", "passport number", "passport no", "passport no.",
        "travel document", "sg passport", "singapore passport",
    ),
    validator=sg_passport_valid,
    canonicalizer=lambda raw: str(raw).strip().upper(),
))

register_recognizer(RecognizerSpec(
    id="sg_bank_account",
    entity_type="SG_BANK_ACCOUNT",
    category="financial",
    region="SG",
    countries=("SG",),
    sensitivity="high",
    description="Singapore bank account number (9-12 digits, no national checksum; context required)",
    regex=_SG_BANK,
    placeholder="<SG_BANK_ACCOUNT>",
    priority=920,
    context_required=True,
    context_keywords=(
        "bank account", "account number", "account no", "account #",
        "bank", "deposit", "savings", "current account", "paynow",
        "fast", "giro", "beneficiary", "transfer",
    ),
    negative_context=_NEGATIVE,
    validator=sg_bank_account_valid,
    canonicalizer=ascii_digits,
))
