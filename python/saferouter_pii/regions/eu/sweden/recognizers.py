"""Sweden personnummer recognizer."""

import datetime
import re

from ....registry import RecognizerSpec, register_recognizer

_PERSONNUMMER = re.compile(
    r"(?<![A-Za-z0-9])(?:(?:19|20)[0-9]{6}[-+]?[0-9]{4}"
    r"|[0-9]{6}[-+][0-9]{4})(?![A-Za-z0-9])"
)


def luhn_valid(value):
    digits = "".join(ch for ch in str(value) if ch in "0123456789")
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


def _valid_date(year, month, day):
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    return True


def personnummer_valid(value):
    s = str(value).strip()
    if re.fullmatch(r"(?:19|20)[0-9]{6}[-+]?[0-9]{4}", s):
        compact = re.sub(r"[-+]", "", s)
        year, month, day = int(compact[:4]), int(compact[4:6]), int(compact[6:8])
        if not _valid_date(year, month, day):
            return False
        digits10 = compact[2:]
    elif re.fullmatch(r"[0-9]{6}[-+][0-9]{4}", s):
        compact = s.replace("-", "").replace("+", "")
        year2, month, day = int(compact[:2]), int(compact[2:4]), int(compact[4:6])
        if 61 <= day <= 91:  # coordination number
            day -= 60
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return False
        possible = False
        for century in (1900, 2000):
            if _valid_date(century + year2, month, day):
                possible = True
                break
        if not possible:
            return False
        digits10 = compact
    else:
        return False
    return luhn_valid(digits10)


register_recognizer(RecognizerSpec(
    id="personnummer",
    entity_type="SE_PERSONNUMMER",
    category="identity",
    region="EU",
    countries=("SE",),
    sensitivity="high",
    description="Swedish personnummer (birth date and Luhn checksum validated)",
    regex=_PERSONNUMMER,
    placeholder="<SE_PERSONNUMMER>",
    priority=90,
    checksum_validated=True,
    validator=personnummer_valid,
    canonicalizer=lambda raw: re.sub(r"[-+]", "", str(raw).strip()),
))
