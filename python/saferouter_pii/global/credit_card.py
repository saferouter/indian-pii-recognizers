import re

from ..core.normalization import ascii_digits
from ..registry import RecognizerSpec, register_recognizer

_CREDIT_CARD = re.compile(
    r"(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){12,18}"
    r"(?![A-Za-z0-9])(?![ -]?[0-9])"
)


def luhn_valid(value):
    digits = ascii_digits(value)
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


register_recognizer(
    RecognizerSpec(
        id="credit_card",
        entity_type="CREDIT_CARD",
        category="financial",
        region="GLOBAL",
        countries=(),
        sensitivity="high",
        description="Payment card number (Luhn checked)",
        regex=_CREDIT_CARD,
        placeholder="<CREDIT_CARD>",
        priority=20,
        checksum_validated=True,
        aliases=("creditcard",),
        validator=luhn_valid,
        canonicalizer=ascii_digits,
    )
)
