"""Finland HETU (henkilötunnus) recognizer."""

import datetime
import re

from ....registry import RecognizerSpec, register_recognizer

_HETU = re.compile(
    r"(?<![A-Za-z0-9])[0-3][0-9][0-1][0-9][0-9]{2}"
    r"[+\-A-Fa-fYXWVUyxwvu][0-9]{3}[0-9A-Za-z](?![A-Za-z0-9])"
)
_CHECK_CHARS = "0123456789ABCDEFHJKLMNPRSTUVWXY"
_CENTURIES = {
    "+": 1800,
    "-": 1900, "Y": 1900, "X": 1900, "W": 1900, "V": 1900, "U": 1900,
    "A": 2000, "B": 2000, "C": 2000, "D": 2000, "E": 2000, "F": 2000,
}


def hetu_valid(value):
    s = str(value).strip().upper()
    if not re.fullmatch(r"[0-3][0-9][0-1][0-9][0-9]{2}[+\-A-FYXWVU][0-9]{3}[0-9A-Y]", s):
        return False
    century = _CENTURIES[s[6]]
    day, month, year2 = int(s[0:2]), int(s[2:4]), int(s[4:6])
    try:
        datetime.date(century + year2, month, day)
    except ValueError:
        return False
    number = int(s[0:6] + s[7:10])
    expected = _CHECK_CHARS[number % 31]
    return expected == s[10]


register_recognizer(RecognizerSpec(
    id="hetu",
    entity_type="FI_HETU",
    category="identity",
    region="EU",
    countries=("FI",),
    sensitivity="high",
    description="Finnish henkilötunnus / HETU (date and mod-31 control character validated)",
    regex=_HETU,
    placeholder="<FI_HETU>",
    priority=560,
    checksum_validated=True,
    validator=hetu_valid,
    canonicalizer=lambda raw: str(raw).strip().upper(),
))
