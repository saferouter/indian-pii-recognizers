import re

from ..core.normalization import ascii_digits
from ..registry import RecognizerSpec, register_recognizer

# E.164 international phone number: "+" plus country code and up to 15
# digits, with optional display grouping.
_PHONE = re.compile(
    r"(?<![A-Za-z0-9])\+[1-9](?:[ -]?[0-9]){6,14}(?![A-Za-z0-9])"
)


def _valid(value):
    digits = ascii_digits(value)
    return 7 <= len(digits) <= 15


register_recognizer(
    RecognizerSpec(
        id="phone",
        entity_type="PHONE_NUMBER",
        category="contact",
        region="GLOBAL",
        countries=(),
        sensitivity="medium",
        description="International phone number in E.164 form",
        regex=_PHONE,
        placeholder="<PHONE_NUMBER>",
        priority=600,
        validator=_valid,
        canonicalizer=ascii_digits,
    )
)
