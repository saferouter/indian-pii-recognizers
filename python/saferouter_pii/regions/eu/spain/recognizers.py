"""Spain DNI and NIE recognizers."""

import re

from ....registry import RecognizerSpec, register_recognizer

_DNI = re.compile(r"(?<![A-Za-z0-9])[0-9]{8}[A-Za-z](?![A-Za-z0-9])")
_NIE = re.compile(r"(?<![A-Za-z0-9])[XYZxyz][0-9]{7}[A-Za-z](?![A-Za-z0-9])")
_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"


def dni_valid(value):
    s = str(value).strip().upper()
    if not re.fullmatch(r"[0-9]{8}[A-Z]", s):
        return False
    return _LETTERS[int(s[:8]) % 23] == s[8]


def nie_valid(value):
    s = str(value).strip().upper()
    if not re.fullmatch(r"[XYZ][0-9]{7}[A-Z]", s):
        return False
    prefix = {"X": "0", "Y": "1", "Z": "2"}[s[0]]
    return _LETTERS[int(prefix + s[1:8]) % 23] == s[8]


register_recognizer(RecognizerSpec(
    id="dni",
    entity_type="ES_DNI",
    category="identity",
    region="EU",
    countries=("ES",),
    sensitivity="high",
    description="Spanish Documento Nacional de Identidad (mod-23 letter checked)",
    regex=_DNI,
    placeholder="<ES_DNI>",
    priority=530,
    checksum_validated=True,
    validator=dni_valid,
    canonicalizer=lambda raw: str(raw).strip().upper(),
))

register_recognizer(RecognizerSpec(
    id="nie",
    entity_type="ES_NIE",
    category="identity",
    region="EU",
    countries=("ES",),
    sensitivity="high",
    description="Spanish Número de Identidad de Extranjero (mod-23 letter checked)",
    regex=_NIE,
    placeholder="<ES_NIE>",
    priority=532,
    checksum_validated=True,
    validator=nie_valid,
    canonicalizer=lambda raw: str(raw).strip().upper(),
))
