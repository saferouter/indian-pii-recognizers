"""Portugal NIF (Número de Identificação Fiscal) recognizer."""

import re

from ....registry import RecognizerSpec, register_recognizer

_NIF = re.compile(r"(?<![0-9])[1235689][0-9]{8}(?![0-9])")


def nif_valid(value):
    s = str(value).strip()
    if not re.fullmatch(r"[1235689][0-9]{8}", s):
        return False
    total = sum(int(d) * w for d, w in zip(s[:8], (9, 8, 7, 6, 5, 4, 3, 2)))
    check = 11 - (total % 11)
    if check >= 10:
        check = 0
    return check == int(s[8])


register_recognizer(RecognizerSpec(
    id="nif",
    entity_type="PT_NIF",
    category="tax_business",
    region="EU",
    countries=("PT",),
    sensitivity="high",
    description="Portuguese Número de Identificação Fiscal (mod-11 check digit validated)",
    regex=_NIF,
    placeholder="<PT_NIF>",
    priority=570,
    checksum_validated=True,
    validator=nif_valid,
    canonicalizer=lambda raw: str(raw).strip(),
))
