"""Identifier classes, regex shapes, context rules and placeholder labels.

Priority order matters: it is the order spans are claimed, so a broad rule
(bank accounts) can never swallow a narrower one (a card number), and the
email rule claims an address before the UPI rule sees it.

The shapes are deliberately broad.  A match is accepted only when its
check digit (where one exists) also passes -- see ``detect``.  Ambiguous
classes are listed in ``CONTEXT_REQUIRED`` and are accepted only when a
relevant keyword appears in the surrounding window.
"""

import re

CLASSES = (
    "email",
    "creditcard",
    "aadhaar",
    "gstin",
    "iec",
    "pan",
    "abha_address",
    "upi",
    "landline",
    "mobile91",
    "mobile",
    "abha",
    "ifsc",
    "passport",
    "voter_id",
    "driving_licence",
    "cin",
    "llpin",
    "tan",
    "din",
    "dob",
    "address",
    "pincode",
    "name",
    "utr",
    "bank",
)

REGEX = {
    # Standard email shape. The local part is bounded to the RFC's 64
    # characters: a failed start can then cost at most ~128 steps, so a
    # single '@' in a long word run can no longer make the scan quadratic
    # (it used to rescan the whole remaining run from every start — a
    # 200k-character paste took ~80s). A longer run still matches; the
    # span just covers the last 64 characters of it.
    "email": re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    # 13-19 digits, contiguous or space/hyphen grouped; Luhn decides.
    "creditcard": re.compile(r"(?<![A-Za-z0-9])(?<!\d[ -])\d(?:[ -]?\d){12,18}(?![A-Za-z0-9])(?![ -]?\d)"),
    # Aadhaar: leading digit 2-9, optionally space-grouped; Verhoeff decides.
    "aadhaar": re.compile(r"(?<![A-Za-z0-9])(?<!\d[ -])[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?![A-Za-z0-9])(?![ -]?\d)"),
    # GSTIN: state + PAN + entity + reserved + check character.
    "gstin": re.compile(r"\b\d{2}[A-Za-z]{5}\d{4}[A-Za-z][1-9A-Z][A-Z0-9][A-Za-z0-9]\b"),
    # IEC: ten-digit legacy code or PAN-shaped current code.  Context is
    # required (see CONTEXT_REQUIRED), so an ordinary PAN is not relabelled.
    "iec": re.compile(r"(?<![A-Za-z0-9])(?:[0-9]{10}|[A-Za-z]{5}[0-9]{4}[A-Za-z])(?![A-Za-z0-9])"),
    # PAN: five letters, four digits, one letter.
    "pan": re.compile(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b"),
    # ABHA address: local part @ abdm / sbx / ndhm.
    "abha_address": re.compile(
        r"\b[A-Za-z0-9._-]{2,64}@(?:[Aa][Bb][Dd][Mm]|[Ss][Bb][Xx]|[Nn][Dd][Hh][Mm])\b"
    ),
    # UPI ID: local part @ alphabetic handle.
    "upi": re.compile(r"\b[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}\b"),
    # +91-prefixed mobile -- the prefix is part of the match; must precede bare.
    "mobile91": re.compile(r"(?<![A-Za-z0-9])\+91[\-\s]?[6-9](?:[\-\s]?\d){9}(?![A-Za-z0-9])(?![ -]?\d)"),
    # Bare 10-digit mobile (also catches other grouped 10-digit numbers).
    "mobile": re.compile(r"(?<![A-Za-z0-9])(?<!\d[ -])[6-9](?:[\-\s]?\d){9}(?![A-Za-z0-9])(?![ -]?\d)"),
    # ABHA number: official 14-digit grouping and legacy 16-digit grouping.
    "abha": re.compile(
        r"(?<![A-Za-z0-9])(?:[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{2}|"
        r"[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4})(?![A-Za-z0-9])(?![ -]?\d)"
    ),
    # IFSC: four letters, 0, six alphanumerics (case-insensitive, like PAN).
    "ifsc": re.compile(r"\b[A-Za-z]{4}0[A-Za-z0-9]{6}\b"),
    # Passport: one letter + seven digits.
    "passport": re.compile(r"(?<![A-Za-z0-9])[A-Za-z][0-9]{7}(?![A-Za-z0-9])"),
    # Voter ID / EPIC: three letters + seven digits.
    "voter_id": re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{3}[0-9]{7}(?![A-Za-z0-9])"),
    # Driving licence: SS RTO YYYY NNNNNNN (optional separators).
    "driving_licence": re.compile(
        r"(?<![A-Za-z0-9])[A-Za-z]{2}[-\s]?[0-9]{2}[-\s]?[0-9]{4}[-\s]?[0-9]{7}(?![A-Za-z0-9])"
    ),
    # CIN: listed/unlisted + NIC + state + year + type + registration.
    "cin": re.compile(
        r"(?<![A-Za-z0-9])[LUlu][0-9]{5}[A-Za-z]{2}[0-9]{4}[A-Za-z]{3}[0-9]{6}(?![A-Za-z0-9])"
    ),
    # LLPIN: three letters, hyphen, four digits.
    "llpin": re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{3}-[0-9]{4}(?![A-Za-z0-9])"),
    # TAN: four letters + five digits + one letter.
    "tan": re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{4}[0-9]{5}[A-Za-z](?![A-Za-z0-9])"),
    # DIN: eight digits.  Context required; never arbitrary 8-digit runs.
    "din": re.compile(r"(?<![A-Za-z0-9])[0-9]{8}(?![A-Za-z0-9])(?![ -]?\d)"),
    # Landline: optional +91, STD code, separator, 6-8 digit subscriber.
    "landline": re.compile(
        r"(?<![A-Za-z0-9])(?:\+?91[\s-]?)?(?:\([0-9]{2,5}\)|[0-9]{2,5})[\s-]"
        r"[0-9]{3,4}[\s-]?[0-9]{3,4}(?![A-Za-z0-9])(?![ -]?\d)"
    ),
    # Date of birth: numeric DD/MM/YYYY, ISO YYYY-MM-DD, or named month.
    "dob": re.compile(
        r"(?<![0-9A-Za-z])(?:"
        r"[0-3]?[0-9][/.-][0-1]?[0-9][/.-](?:19|20)[0-9]{2}"
        r"|(?:19|20)[0-9]{2}[/.-][0-1]?[0-9][/.-][0-3]?[0-9]"
        r"|[0-3]?[0-9]\s+[A-Za-z]{3,9},?\s+(?:19|20)[0-9]{2}"
        r"|[A-Za-z]{3,9}\s+[0-3]?[0-9],?\s+(?:19|20)[0-9]{2}"
        r")(?![0-9A-Za-z])"
    ),
    # Residential address heuristic: bounded house/locality + street cue
    # + optional locality and 6-digit PIN.  Context required.
    "address": re.compile(
        r"(?i)(?<![A-Za-z0-9])"
        r"(?:(?:(?:Flat|House|Plot|Door|Shop|Unit|Apt|Apartment)[ \t]+)?"
        r"[0-9]{1,4}(?:st|nd|rd|th)?[A-Za-z]?[,\s]+)?"
        r"(?:[A-Za-z][A-Za-z.'-]{0,24}[,\s]+){0,5}?"
        r"(?:Road|Rd|Street|St|Lane|Nagar|Colony|Sector|Phase|Block|Village|"
        r"Tehsil|District|Taluk|Apartment|Apartments|Flats?|Building|Marg|"
        r"Chowk|Park|Society|Layout|Extension|Cross|Residency|Heights|"
        r"Enclave|Vihar)"
        r"(?![A-Za-z])"
        r"(?:[,\s]+(?:[A-Za-z][A-Za-z.'-]{0,24}|"
        r"[0-9]{1,4}(?:st|nd|rd|th)?[A-Za-z]?(?![0-9A-Za-z]))){0,4}"
    ),
    # PIN code: six digits, leading 1-8.  Context required.
    "pincode": re.compile(r"(?<![A-Za-z0-9])[1-8][0-9]{5}(?![A-Za-z0-9])(?![ -]?\d)"),
    # Name heuristic: two to four capitalised words.  Context required;
    # single-word names and regional scripts are left to the optional NER
    # adapter.
    "name": re.compile(
        r"(?<![A-Za-z])[A-Z][A-Za-z.'-]{0,24}"
        r"(?:[ \t]+[A-Z][A-Za-z.'-]{0,24}){1,3}(?![A-Za-z])"
    ),
    # UTR / transaction reference: 12-22 alphanumerics with at least one digit.
    "utr": re.compile(
        r"(?<![A-Za-z0-9])(?=[A-Za-z0-9]{0,21}[0-9])"
        r"[A-Za-z0-9]{12,22}(?![A-Za-z0-9])"
    ),
    # Bank accounts: 9 or more digits, contiguous or space/hyphen grouped.
    # (Real Indian accounts are 9-18 digits, but the pattern is
    # deliberately unbounded — a 19+ digit run still matches, because
    # over-matching is the safe direction. Bounding it is a detection
    # change that needs benchmark evidence, not a comment fix.)
    "bank": re.compile(r"(?<![A-Za-z0-9])(?<!\d[ -])\d(?:[ -]?\d){8,}(?![A-Za-z0-9])(?![ -]?\d)"),
}

# --- Match strength ----------------------------------------------------
#
# Shape-only classes match without any proof the value is what it looks
# like ("123456789012" may be an account number or an order id). A context
# keyword within ±40 characters of a match upgrades it to strong; see
# ``detect.Identifier.strength``. Detection itself never changes.

CONTEXT_WINDOW = 40

# The 4th character of a PAN encodes the holder type (CBDT's list: P
# individual, C company, H HUF, F firm, A AOP, T trust, B BOI, L local
# authority, J artificial juridical person, G government).
PAN_HOLDERS = frozenset("PCHFATBLJG")

# Keywords that vouch for a shape-only match. PAN's keywords rescue
# example and documentation PANs whose holder character is not a real one
# (the canonical example PAN ``ABCDE1234F`` has "D" in that position).
CONTEXT_KEYWORDS = {
    "bank": (
        "account", "a/c", "acct", "savings", "neft", "imps", "rtgs",
        "ifsc", "micr", "bank", "branch", "beneficiary", "deposit",
    ),
    # IFSC is matched case-insensitively, so lowercase junk like
    # ``item0000001`` fits the shape; bank context rescues a lowercase code
    # written in prose, and an all-uppercase prefix is strong on its own.
    "ifsc": (
        "account", "a/c", "acct", "savings", "neft", "imps", "rtgs",
        "ifsc", "micr", "bank", "branch", "beneficiary", "deposit",
    ),
    "mobile": ("mobile", "phone", "contact", "call", "whatsapp", "cell", "tel"),
    "abha": ("abha", "abdm", "health id", "ayushman", "pmjay", "pm-jay"),
    "pan": ("pan", "permanent account", "income tax"),
    "passport": (
        "passport", "passport number", "passport no", "passport no.",
        "travel document", "पासपोर्ट",
    ),
    "voter_id": (
        "voter", "voter id", "voter card", "epic", "epic number",
        "election", "electoral", "elector", "मतदाता", "मतदाता पहचान",
    ),
    "driving_licence": (
        "driving licence", "driving license", "driving licence no",
        "driving license no", "driving licence number", "driving license number",
        "dl", "dl no", "sarathi", "ड्राइविंग लाइसेंस",
    ),
    "cin": (
        "cin", "corporate identification number",
        "corporate identity number", "company identification number",
        "mca", "registration number",
    ),
    "llpin": (
        "llpin", "llp", "llp identification number", "limited liability partnership", "mca",
    ),
    "tan": (
        "tan", "tax deduction", "tax collected", "tds", "tcs", "withholding",
    ),
    "din": ("din", "director identification number", "director identification no", "director id"),
    "iec": ("iec", "import export code", "importer exporter code", "importer-exporter code", "dgft"),
    "utr": (
        "utr", "unique transaction reference", "transaction reference",
        "transaction ref", "neft reference", "rtgs reference", "rrn",
        "bank reference",
    ),
    "landline": (
        "landline", "tel", "telephone", "phone", "std", "landline number",
        "office number",
    ),
    "pincode": (
        "pin", "pincode", "pin code", "postal code", "post code", "zip",
        "zip code", "address", "pata", "पता",
        # Street cues also vouch for a PIN at the end of a long address.
        "road", "rd", "street", "st", "lane", "nagar", "colony", "sector",
        "phase", "block", "village", "tehsil", "district", "taluk",
        "apartment", "apartments", "flat", "flats", "building", "marg",
        "chowk", "park", "society", "layout", "extension", "cross",
        "residency", "heights", "enclave", "vihar",
    ),
    "dob": (
        "dob", "d.o.b", "date of birth", "birth date", "birthdate", "born",
        "जन्म", "जन्म तिथि", "janm tithi",
    ),
    "name": (
        "name", "full name", "customer name", "patient name", "employee name",
        "naam", "नाम", "mr", "mrs", "ms", "miss", "dr", "shri", "smt", "sri",
        "kumari", "prof",
    ),
    "address": (
        "address", "addr", "residence", "residential", "mailing address",
        "home address", "permanent address", "correspondence address",
        "pata", "पता", "निवास",
    ),
}

# Classes that are accepted only when a context keyword is present in the
# match window. This keeps ambiguous shapes (8-digit DIN, 6-digit PIN,
# dates, short references, names) from matching arbitrary text.
CONTEXT_REQUIRED = frozenset(
    ("din", "iec", "utr", "landline", "pincode", "dob", "name", "address")
)

PLACEHOLDERS = {
    "email": "<EMAIL_ADDRESS>",
    "creditcard": "<CREDIT_CARD>",
    "aadhaar": "<AADHAAR>",
    "gstin": "<GSTIN>",
    "iec": "<IEC>",
    "pan": "<PAN>",
    "abha_address": "<ABHA_ADDRESS>",
    "upi": "<UPI_ID>",
    "mobile91": "<PHONE_NUMBER>",
    "mobile": "<PHONE_NUMBER>",
    "abha": "<ABHA_NUMBER>",
    "ifsc": "<IFSC_CODE>",
    "passport": "<PASSPORT>",
    "voter_id": "<VOTER_ID>",
    "driving_licence": "<DRIVING_LICENCE>",
    "cin": "<CIN>",
    "llpin": "<LLPIN>",
    "tan": "<TAN>",
    "din": "<DIN>",
    "landline": "<LANDLINE>",
    "dob": "<DATE_OF_BIRTH>",
    "address": "<ADDRESS>",
    "pincode": "<PINCODE>",
    "name": "<PERSON_NAME>",
    "utr": "<UTR>",
    "bank": "<BANK_ACCOUNT>",
}
