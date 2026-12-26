"""Poland PESEL recognizer."""

import datetime
import re

from ....registry import RecognizerSpec, register_recognizer

_PESEL = re.compile(r"(?<![0-9])[0-9]{11}(?![0-9])")
_WEIGHTS = (1, 3, 7, 9, 1, 3, 7, 9, 1, 3)


def pesel_valid(value):
    s = str(value).strip()
    if not re.fullmatch(r"[0-9]{11}", s):
        return False
    total = sum(int(d) * w for d, w in zip(s[:10], _WEIGHTS))
    check = (10 - total % 10) % 10
    if check != int(s[10]):
        return False
    month_raw = int(s[2:4])
    if 1 <= month_raw <= 12:
        century, month = 1900, month_raw
    elif 21 <= month_raw <= 32:
        century, month = 2000, month_raw - 20
    elif 41 <= month_raw <= 52:
        century, month = 2100, month_raw - 40
    elif 61 <= month_raw <= 72:
        century, month = 2200, month_raw - 60
    elif 81 <= month_raw <= 92:
        century, month = 1800, month_raw - 80
    else:
        return False
    year = century + int(s[:2])
    day = int(s[4:6])
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    return True


register_recognizer(RecognizerSpec(
    id="pesel",
    entity_type="PL_PESEL",
    category="identity",
    region="EU",
    countries=("PL",),
    sensitivity="high",
    description="Polish PESEL (checksum and encoded birth date validated)",
    regex=_PESEL,
    placeholder="<PL_PESEL>",
    priority=550,
    checksum_validated=True,
    validator=pesel_valid,
    canonicalizer=lambda raw: str(raw).strip(),
))
