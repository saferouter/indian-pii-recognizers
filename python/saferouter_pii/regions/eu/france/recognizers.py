"""France NIR (numéro de sécurité sociale) recognizer."""

import re

from ....registry import RecognizerSpec, register_recognizer

_NIR = re.compile(
    r"(?<![A-Za-z0-9])[12][ ]?[0-9]{2}[ ]?[0-9]{2}[ ]?"
    r"(?:2[ABab]|[0-9]{2})[ ]?[0-9]{3}[ ]?[0-9]{3}[ ]?[0-9]{2}"
    r"(?![A-Za-z0-9])"
)


def _compact(value):
    return re.sub(r"[ .]", "", str(value).strip()).upper()


def nir_key(body13):
    """NIR mod-97 key; Corsican 2A/2B count as 19/18."""
    body = str(body13).upper()
    if len(body) != 13 or not re.fullmatch(r"[0-9]{5}(?:[0-9]{2}|2[AB])[0-9]{6}", body):
        raise ValueError("NIR body must have 13 characters")
    numeric = body.replace("2A", "19").replace("2B", "18")
    return f"{97 - (int(numeric) % 97):02d}"


def nir_valid(value):
    s = _compact(value)
    if not re.fullmatch(r"[12][0-9]{4}(?:[0-9]{2}|2[AB])[0-9]{6}[0-9]{2}", s):
        return False
    month = int(s[3:5])
    if not (1 <= month <= 12 or 20 <= month <= 42):
        return False
    dept = s[5:7]
    if dept == "2A":
        pass
    elif dept == "2B":
        pass
    elif dept == "96":
        return False
    elif dept.isdigit() and not ("01" <= dept <= "99"):
        return False
    return nir_key(s[:13]) == s[13:]


register_recognizer(RecognizerSpec(
    id="nir",
    entity_type="FR_NIR",
    category="identity",
    region="EU",
    countries=("FR",),
    sensitivity="high",
    description="French NIR / numéro de sécurité sociale (mod-97 key checked)",
    regex=_NIR,
    placeholder="<FR_NIR>",
    priority=15,
    checksum_validated=True,
    validator=nir_valid,
    canonicalizer=_compact,
))
