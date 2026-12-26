import re

from ...core.normalization import ascii_digits
from ...registry import RecognizerSpec, register_recognizer

_SSN = re.compile(
    r"(?<![A-Za-z0-9])(?:[0-9]{3}-[0-9]{2}-[0-9]{4}"
    r"|[0-9]{3} [0-9]{2} [0-9]{4}|[0-9]{9})(?![A-Za-z0-9])"
)

_ITIN = re.compile(
    r"(?<![A-Za-z0-9])(?:[0-9]{3}-[0-9]{2}-[0-9]{4}"
    r"|[0-9]{3} [0-9]{2} [0-9]{4}|[0-9]{9})(?![A-Za-z0-9])"
)


def ssn_valid(value):
    digits = ascii_digits(value)
    if len(digits) != 9:
        return False
    area = int(digits[0:3])
    group = int(digits[3:5])
    serial = int(digits[5:9])
    if area == 0 or area == 666 or area >= 900:
        return False
    if group == 0 or serial == 0:
        return False
    return True


_ITIN_GROUPS = frozenset(
    list(range(70, 89)) + list(range(90, 93)) + list(range(94, 100))
)


def itin_valid(value):
    digits = ascii_digits(value)
    if len(digits) != 9 or digits[0] != "9":
        return False
    return int(digits[3:5]) in _ITIN_GROUPS


_EIN_PREFIXES = frozenset(
    [f"{n:02d}" for n in list(range(1, 7)) + list(range(10, 17))]
    + [f"{n:02d}" for n in list(range(20, 28)) + list(range(30, 40))]
    + [f"{n:02d}" for n in list(range(40, 49)) + list(range(50, 69))]
    + [f"{n:02d}" for n in list(range(71, 78)) + list(range(80, 89))]
    + [f"{n:02d}" for n in list(range(90, 96)) + [98, 99]]
)
_EIN = re.compile(r"(?<![A-Za-z0-9])[0-9]{2}-[0-9]{7}(?![A-Za-z0-9])")


def ein_valid(value):
    raw = str(value).strip()
    if not re.fullmatch(r"[0-9]{2}-[0-9]{7}", raw):
        return False
    return raw[:2] in _EIN_PREFIXES


_ROUTING = re.compile(r"(?<![A-Za-z0-9])[0-9]{9}(?![A-Za-z0-9])")
_ROUTING_PREFIX_RANGES = ((0, 12), (21, 32), (61, 72), (80, 80))


def routing_valid(value):
    s = str(value).strip()
    if not re.fullmatch(r"[0-9]{9}", s):
        return False
    prefix = int(s[:2])
    if not any(low <= prefix <= high for low, high in _ROUTING_PREFIX_RANGES):
        return False
    total = 0
    for i, ch in enumerate(s):
        weight = (3, 7, 1)[i % 3]
        total += int(ch) * weight
    return total % 10 == 0


_US_PHONE = re.compile(
    r"(?<![A-Za-z0-9])(?:\+1[ .-]?)?"
    r"(?:\([2-9][0-9]{2}\)|[2-9][0-9]{2})[ .-]?"
    r"[2-9][0-9]{2}[ .-]?[0-9]{4}(?![A-Za-z0-9])"
)


def us_phone_valid(value):
    digits = ascii_digits(value)
    if len(digits) == 11 and digits[0] == "1":
        digits = digits[1:]
    if len(digits) != 10:
        return False
    area, exchange = digits[:3], digits[3:6]
    if area[0] in "01" or exchange[0] in "01":
        return False
    if area[1:] == "11" or exchange[1:] == "11":
        return False
    return True


_US_BANK = re.compile(
    r"(?<![A-Za-z0-9])(?<![0-9][ -])[0-9]{8,17}"
    r"(?![A-Za-z0-9])(?![ -]?[0-9])"
)

_US_PASSPORT = re.compile(
    r"(?<![A-Za-z0-9])(?:[0-9]{9}|C[0-9]{8})(?![A-Za-z0-9])"
)


def us_passport_valid(value):
    return bool(re.fullmatch(r"(?:[0-9]{9}|C[0-9]{8})", str(value).strip().upper()))


_US_DL = re.compile(
    r"(?<![A-Za-z0-9])(?:[A-Za-z][0-9]{11,12}|[A-Za-z][0-9]{7}|[0-9]{8,9})(?![A-Za-z0-9])"
)


def us_dl_valid(value):
    s = str(value).strip().upper()
    if re.fullmatch(r"[A-Z][0-9]{7}", s):  # California
        return True
    if re.fullmatch(r"[A-Z][0-9]{12}", s):  # Florida
        return True
    if re.fullmatch(r"[A-Z][0-9]{11}", s):  # Illinois
        return True
    if re.fullmatch(r"[0-9]{9}", s):  # New York (legacy)
        return True
    if re.fullmatch(r"[0-9]{8}", s):  # Texas / Pennsylvania
        return True
    return False


def us_bank_account_valid(value):
    return bool(re.fullmatch(r"[0-9]{8,17}", str(value)))


def _us_phone_digits(raw):
    digits = ascii_digits(raw)
    if len(digits) == 11 and digits[0] == "1":
        return digits[1:]
    return digits


def _us_phone_strength(raw, window):
    from ...core.context import has_keyword_match

    keywords = (
        "phone", "call", "mobile", "cell", "tel", "telephone",
        "contact", "whatsapp", "text", "fax",
    )
    if raw.startswith("+1") or has_keyword_match(keywords, window):
        return "strong"
    return "weak"


register_recognizer(RecognizerSpec(
    id="ssn",
    entity_type="US_SSN",
    category="identity",
    region="US",
    countries=("US",),
    sensitivity="high",
    description="United States Social Security Number (structural SSA rules, no checksum)",
    regex=_SSN,
    placeholder="<US_SSN>",
    priority=330,
    context_required=True,
    context_keywords=("ssn", "social security", "social security number", "social security no", "ssn number"),
    validator=ssn_valid,
    canonicalizer=ascii_digits,
))

register_recognizer(RecognizerSpec(
    id="itin",
    entity_type="US_ITIN",
    category="tax_business",
    region="US",
    countries=("US",),
    sensitivity="high",
    description="United States Individual Taxpayer Identification Number",
    regex=_ITIN,
    placeholder="<US_ITIN>",
    priority=340,
    context_required=True,
    context_keywords=("itin", "individual taxpayer identification", "individual taxpayer identification number", "taxpayer identification number"),
    validator=itin_valid,
    canonicalizer=ascii_digits,
))

register_recognizer(RecognizerSpec(
    id="ein",
    entity_type="US_EIN",
    category="tax_business",
    region="US",
    countries=("US",),
    sensitivity="medium",
    description="United States Employer Identification Number (business identifier)",
    regex=_EIN,
    placeholder="<US_EIN>",
    priority=350,
    is_business_identifier=True,
    context_required=True,
    context_keywords=("ein", "employer identification", "employer identification number", "fein", "federal tax id", "federal tax identification"),
    validator=ein_valid,
    canonicalizer=ascii_digits,
))

register_recognizer(RecognizerSpec(
    id="us_passport",
    entity_type="US_PASSPORT",
    category="identity",
    region="US",
    countries=("US",),
    sensitivity="high",
    description="United States passport number (9 digits, context required)",
    regex=_US_PASSPORT,
    placeholder="<US_PASSPORT>",
    priority=360,
    context_required=True,
    context_keywords=("passport", "passport number", "passport no", "passport no.", "travel document", "us passport", "united states passport"),
    validator=us_passport_valid,
    canonicalizer=lambda raw: str(raw).strip().upper(),
))

register_recognizer(RecognizerSpec(
    id="us_drivers_license",
    entity_type="US_DRIVERS_LICENSE",
    category="identity",
    region="US",
    countries=("US",),
    sensitivity="high",
    description="United States driver's licence (heuristic shapes for CA, FL, IL, NY, TX, PA; context required)",
    regex=_US_DL,
    placeholder="<US_DRIVERS_LICENSE>",
    priority=370,
    context_required=True,
    context_keywords=("driver license", "driver's license", "drivers license", "driving license", "driver licence", "drivers licence", "driving licence", "dl", "dl no"),
    validator=us_dl_valid,
    canonicalizer=lambda raw: re.sub(r"[^A-Za-z0-9]", "", str(raw)).upper(),
))

register_recognizer(RecognizerSpec(
    id="us_routing_number",
    entity_type="US_ROUTING_NUMBER",
    category="financial",
    region="US",
    countries=("US",),
    sensitivity="medium",
    description="United States ABA routing transit number (checksum and prefix checked)",
    regex=_ROUTING,
    placeholder="<US_ROUTING_NUMBER>",
    priority=380,
    checksum_validated=True,
    validator=routing_valid,
    canonicalizer=ascii_digits,
))

register_recognizer(RecognizerSpec(
    id="us_bank_account",
    entity_type="US_BANK_ACCOUNT",
    category="financial",
    region="US",
    countries=("US",),
    sensitivity="high",
    description="United States bank account number (8-17 digits, context required)",
    regex=_US_BANK,
    placeholder="<US_BANK_ACCOUNT>",
    priority=910,
    context_required=True,
    context_keywords=("bank account", "account number", "account no", "account #", "checking", "savings", "ach", "wire", "deposit", "beneficiary"),
    negative_context=("order", "tracking", "reference", "timestamp", "sku", "batch", "ticket"),
    validator=us_bank_account_valid,
    canonicalizer=ascii_digits,
))

register_recognizer(RecognizerSpec(
    id="us_phone",
    entity_type="US_PHONE",
    category="contact",
    region="US",
    countries=("US",),
    sensitivity="medium",
    description="United States NANP phone number (area/exchange rules, +1 or context)",
    regex=_US_PHONE,
    placeholder="<US_PHONE>",
    priority=400,
    context_keywords=("phone", "call", "mobile", "cell", "tel", "telephone", "contact", "whatsapp", "text", "fax"),
    negative_context=("order", "tracking", "reference", "timestamp", "sku", "batch", "ticket"),
    negative_exempt=lambda raw: raw.startswith("+1"),
    validator=us_phone_valid,
    canonicalizer=_us_phone_digits,
    strength_fn=_us_phone_strength,
))
