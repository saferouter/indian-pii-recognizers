"""Netherlands BSN (burgerservicenummer) recognizer."""

import re

from ....registry import RecognizerSpec, register_recognizer

_BSN = re.compile(r"(?<![0-9])[1-9][0-9]{8}(?![0-9])")


def bsn_valid(value):
    s = str(value).strip()
    if not re.fullmatch(r"[0-9]{9}", s) or s[0] == "0":
        return False
    total = sum(int(d) * w for d, w in zip(s[:8], (9, 8, 7, 6, 5, 4, 3, 2)))
    total -= int(s[8])
    return total % 11 == 0


register_recognizer(RecognizerSpec(
    id="bsn",
    entity_type="NL_BSN",
    category="identity",
    region="EU",
    countries=("NL",),
    sensitivity="high",
    description="Dutch Burgerservicenummer (11-test checksum validated)",
    regex=_BSN,
    placeholder="<NL_BSN>",
    priority=540,
    checksum_validated=True,
    validator=bsn_valid,
    canonicalizer=lambda raw: str(raw).strip(),
))
