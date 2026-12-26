"""Italy Codice Fiscale recognizer."""

import re

from ....registry import RecognizerSpec, register_recognizer

_CF = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]{6}[0-9]{2}[ABCDEHLMPRSTabcdehlmprst][0-9]{2}"
    r"[A-Za-z][0-9]{3}[A-Za-z](?![A-Za-z0-9])"
)

_MONTH_LETTERS = frozenset("ABCDEHLMPRST")
_ODD = {
    "0": 1, "1": 0, "2": 5, "3": 7, "4": 9, "5": 13, "6": 15,
    "7": 17, "8": 19, "9": 21,
    "A": 1, "B": 0, "C": 5, "D": 7, "E": 9, "F": 13, "G": 15,
    "H": 17, "I": 19, "J": 21, "K": 2, "L": 4, "M": 18, "N": 20,
    "O": 11, "P": 3, "Q": 6, "R": 8, "S": 12, "T": 14, "U": 16,
    "V": 10, "W": 22, "X": 25, "Y": 24, "Z": 23,
}


def codice_fiscale_check_char(first15):
    s = str(first15).strip().upper()
    if len(s) != 15 or not re.fullmatch(r"[A-Z0-9]{15}", s):
        raise ValueError("Codice Fiscale check character needs 15 alphanumerics")
    total = 0
    for i, ch in enumerate(s):
        if i % 2 == 0:  # 1-based odd positions
            total += _ODD[ch]
        else:
            total += int(ch) if ch.isdigit() else ord(ch) - ord("A")
    return chr(ord("A") + total % 26)


def codice_fiscale_valid(value):
    s = str(value).strip().upper()
    if not re.fullmatch(r"[A-Z]{6}[0-9]{2}[ABCDEHLMPRST][0-9]{2}[A-Z][0-9]{3}[A-Z]", s):
        return False
    day = int(s[9:11])
    if not (1 <= day <= 31 or 41 <= day <= 71):
        return False
    return codice_fiscale_check_char(s[:15]) == s[15]


register_recognizer(RecognizerSpec(
    id="codice_fiscale",
    entity_type="IT_CODICE_FISCALE",
    category="tax_business",
    region="EU",
    countries=("IT",),
    sensitivity="high",
    description="Italian Codice Fiscale (16 characters, check character validated)",
    regex=_CF,
    placeholder="<IT_CODICE_FISCALE>",
    priority=520,
    checksum_validated=True,
    validator=codice_fiscale_valid,
    canonicalizer=lambda raw: str(raw).strip().upper(),
))
