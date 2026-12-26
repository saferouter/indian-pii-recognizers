"""Belgium National Register Number recognizer."""

import datetime
import re

from ....registry import RecognizerSpec, register_recognizer

_NRN = re.compile(r"(?<![0-9])[0-9]{11}(?![0-9])")


def _valid_in_century(s, century):
    year = century + int(s[0:2])
    month = int(s[2:4])
    day = int(s[4:6])
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    base = s[:9]
    if century >= 2000:
        base = "2" + base
    expected = 97 - (int(base) % 97)
    return expected == int(s[9:11])


def national_register_number_valid(value):
    s = str(value).strip()
    if not re.fullmatch(r"[0-9]{11}", s):
        return False
    return _valid_in_century(s, 1900) or _valid_in_century(s, 2000)


register_recognizer(RecognizerSpec(
    id="national_register_number",
    entity_type="BE_NATIONAL_REGISTER_NUMBER",
    category="identity",
    region="EU",
    countries=("BE",),
    sensitivity="high",
    description="Belgian National Register Number (birth date and mod-97 check validated)",
    regex=_NRN,
    placeholder="<BE_NATIONAL_REGISTER_NUMBER>",
    priority=580,
    checksum_validated=True,
    validator=national_register_number_valid,
    canonicalizer=lambda raw: str(raw).strip(),
))
