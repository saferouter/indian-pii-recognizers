import re

from ..registry import RecognizerSpec, register_recognizer

# Country-specific IBAN lengths (ISO 13616 registry).
IBAN_LENGTHS = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28,
    "BA": 20, "BE": 16, "BG": 22, "BH": 22, "BR": 29, "BY": 28,
    "CH": 21, "CR": 22, "CY": 28, "CZ": 24, "DE": 22, "DJ": 27,
    "DK": 18, "DO": 28, "EE": 20, "EG": 29, "ES": 24, "FI": 18,
    "FK": 18, "FO": 18, "FR": 27, "GB": 22, "GE": 22, "GI": 23,
    "GL": 18, "GR": 27, "GT": 28, "HR": 21, "HU": 28, "IE": 22,
    "IL": 23, "IQ": 23, "IS": 26, "IT": 27, "JO": 30, "KW": 30,
    "KZ": 20, "LB": 28, "LC": 32, "LI": 21, "LT": 20, "LU": 20,
    "LV": 21, "LY": 25, "MC": 27, "MD": 24, "ME": 22, "MK": 19,
    "MR": 27, "MT": 31, "MU": 30, "NI": 28, "NL": 18, "NO": 15,
    "OM": 23, "PK": 24, "PL": 28, "PS": 29, "PT": 25, "QA": 29,
    "RO": 24, "RS": 22, "SA": 24, "SC": 31, "SD": 18, "SE": 24,
    "SI": 19, "SK": 24, "SM": 27, "SO": 23, "ST": 25, "SV": 28,
    "TL": 23, "TN": 24, "TR": 26, "UA": 29, "VA": 22, "VG": 24,
    "XK": 20, "YE": 30,
}
IBAN_COUNTRIES = tuple(sorted(IBAN_LENGTHS))


def _country_pattern(code, length):
    body = code + "[0-9]{2}"
    remaining = length - 4
    full = remaining // 4
    rem = remaining % 4
    if full:
        body += "(?:[ -]?[A-Z0-9]{4}){%d}" % full
    if rem:
        body += "(?:[ -]?[A-Z0-9]{%d})" % rem
    return body


# One alternative per country: the country code pins the exact length, so a
# following word (``BE68539007547034 from John``) can never be absorbed into
# a longer, invalid candidate — previously the pattern tried the longest
# country length first and validation never retried shorter ones. IGNORECASE
# keeps lowercase IBANs matching, as before.
_IBAN_BODY = "|".join(
    _country_pattern(code, IBAN_LENGTHS[code]) for code in IBAN_COUNTRIES
)
_IBAN = re.compile(
    r"(?<![A-Za-z0-9])(?:" + _IBAN_BODY + r")(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def _compact(value):
    return re.sub(r"[\s-]", "", str(value)).upper()


def _valid(value):
    compact = _compact(value)
    if len(compact) < 15:
        return False
    country = compact[:2]
    expected = IBAN_LENGTHS.get(country)
    if expected is None or len(compact) != expected:
        return False
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]+", compact):
        return False
    rearranged = compact[4:] + compact[:4]
    numeric = "".join(
        str(ord(ch) - ord("A") + 10) if ch.isalpha() else ch for ch in rearranged
    )
    return int(numeric) % 97 == 1


register_recognizer(
    RecognizerSpec(
        id="iban",
        entity_type="IBAN_CODE",
        category="financial",
        region="GLOBAL",
        countries=IBAN_COUNTRIES,
        sensitivity="high",
        description="International Bank Account Number (mod-97 and country length checked)",
        regex=_IBAN,
        placeholder="<IBAN>",
        priority=30,
        checksum_validated=True,
        validator=_valid,
        canonicalizer=_compact,
    )
)
