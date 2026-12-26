"""Germany Steuer-Identifikationsnummer (IdNr) recognizer."""

import re
from collections import Counter

from ....registry import RecognizerSpec, register_recognizer

_STEUER_ID = re.compile(
    r"(?<![A-Za-z0-9])[0-9](?:[ .]?[0-9]){10}"
    r"(?![A-Za-z0-9])(?![ .]?[0-9])"
)


def _compact(value):
    return re.sub(r"[ .]", "", str(value).strip())


def steuer_id_check_digit(first10):
    """ISO/IEC 7064 MOD 11,10 check digit used by the German IdNr."""
    digits = str(first10)
    if len(digits) != 10 or not digits.isdigit():
        raise ValueError("Steuer-ID check digit needs ten digits")
    product = 10
    for ch in digits:
        total = (int(ch) + product) % 10
        if total == 0:
            total = 10
        product = (total * 2) % 11
    check = 11 - product
    return 0 if check == 10 else check


def steuer_id_valid(value):
    s = _compact(value)
    if not re.fullmatch(r"[0-9]{11}", s) or s[0] == "0":
        return False
    first10 = s[:10]
    counts = Counter(first10)
    # Exactly one digit is repeated (twice, or three times since 2016).
    repeated = [digit for digit, count in counts.items() if count > 1]
    if len(repeated) != 1:
        return False
    repeated_digit = repeated[0]
    if counts[repeated_digit] not in (2, 3):
        return False
    if counts[repeated_digit] == 3 and (repeated_digit * 3) in first10:
        return False
    return steuer_id_check_digit(first10) == int(s[10])


register_recognizer(RecognizerSpec(
    id="steuer_id",
    entity_type="DE_STEUER_ID",
    category="tax_business",
    region="EU",
    countries=("DE",),
    sensitivity="high",
    description="German Steuer-Identifikationsnummer (IdNr, ISO 7064 MOD 11,10 checked)",
    regex=_STEUER_ID,
    placeholder="<DE_STEUER_ID>",
    priority=500,
    checksum_validated=True,
    validator=steuer_id_valid,
    canonicalizer=_compact,
))
