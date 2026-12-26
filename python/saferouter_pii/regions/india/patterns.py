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

from ...core.normalization import WHITESPACE_CLASS as _WS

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
    "address",
    "pincode",
    "name",
    "utr",
    "bank",
)

# Indic script word characters used by the name heuristic.  Digits and
# sentence punctuation (such as the Devanagari danda) are excluded so a
# name span never absorbs them; digits are normalised before matching.
INDIC_WORD_CLASS = (
    r"\u0900-\u0963\u0970-\u097f"  # Devanagari
    r"\u0980-\u09e3\u09f0-\u09ff"  # Bengali
    r"\u0a01-\u0a65\u0a70-\u0a7f"  # Gurmukhi
    r"\u0a81-\u0ae5\u0af0-\u0aff"  # Gujarati
    r"\u0b01-\u0b65\u0b70-\u0b7f"  # Oriya
    r"\u0b82-\u0be5\u0bf0-\u0bff"  # Tamil
    r"\u0c00-\u0c65\u0c70-\u0c7f"  # Telugu
    r"\u0c80-\u0ce5\u0cf0-\u0cff"  # Kannada
    r"\u0d00-\u0d65\u0d70-\u0d7f"  # Malayalam
)
NAME_BOUNDARY_CLASS = "A-Za-z" + INDIC_WORD_CLASS
# A Latin name token ends in a letter.  A dot is allowed only for a known
# title abbreviation or a single-letter initial, so sentence-final periods
# are never swallowed into a name span.
LATIN_NAME_TOKEN = (
    r"(?:(?:Dr|Mr|Mrs|Ms|Miss|Prof|Shri|Smt|Sri|Kumari)\.|[A-Z]\.|[A-Z][A-Za-z'-]*)"
)
INDIC_NAME_TOKEN = r"[" + INDIC_WORD_CLASS + r"]{1,32}"
NAME_TOKEN = r"(?:" + LATIN_NAME_TOKEN + r"|" + INDIC_NAME_TOKEN + r")"
# Address words likewise end in a letter; an internal dot is allowed only
# when it is followed by another letter.  Common dotted abbreviations and
# initials (St., Rd., No., M.G.) remain valid word tokens, while a
# sentence-final period is not swallowed into the address span.
ADDRESS_ABBREVIATION = (
    r"(?:(?:[A-Za-z]\.){1,4}|"
    r"(?:St|Rd|No|Dr|Mr|Mrs|Ms|Prof|Apt|Ave|Blvd|Ln|Sq|Hwy|Dept|Dist|Dt|"
    r"Jr|Sr|Mt|Ft|Co|Ltd|Inc|Govt)\.)"
)
ADDRESS_WORD = (
    r"(?:" + ADDRESS_ABBREVIATION + r"|"
    r"[A-Za-z](?:[A-Za-z'-]|\.(?=[A-Za-z])){0,23}[A-Za-z]?)"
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
    # `\d` is spelled `[0-9]`, matching JS \d (ASCII-only); Python's Unicode
    # \d would match non-normalised Unicode digits that JS never sees.
    "creditcard": re.compile(
        r"(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){12,18}"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # Aadhaar: leading digit 2-9, optionally space-grouped; Verhoeff decides.
    # The trailing digit tail is consumed so a glued number (e.g. an issue
    # year) cannot hide the number; narrow_fn re-finds the 12-digit core.
    "aadhaar": re.compile(
        r"(?<![A-Za-z0-9])(?<![0-9][ -])[2-9][0-9]{3}(?:-|" + _WS + r")?"
        r"[0-9]{4}(?:-|" + _WS + r")?[0-9]{4}"
        r"(?:(?:-| )?[0-9])*"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # GSTIN: state + PAN + entity + reserved + check character.
    # Explicit ASCII word boundaries mirror JS \b; Python's \b is Unicode.
    "gstin": re.compile(
        r"(?<![A-Za-z0-9_])[0-9]{2}[A-Za-z]{5}[0-9]{4}[A-Za-z]"
        r"[1-9A-Z][A-Z0-9][A-Za-z0-9](?![A-Za-z0-9_])"
    ),
    # IEC: ten-digit legacy code or PAN-shaped current code.  Context is
    # required (see CONTEXT_REQUIRED), so an ordinary PAN is not relabelled.
    "iec": re.compile(r"(?<![A-Za-z0-9])(?:[0-9]{10}|[A-Za-z]{5}[0-9]{4}[A-Za-z])(?![A-Za-z0-9])"),
    # PAN: five letters, four digits, one letter.
    "pan": re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]{5}[0-9]{4}[A-Za-z](?![A-Za-z0-9_])"),
    # ABHA address: local part @ abdm / sbx / ndhm. The trailing lookahead
    # rejects a following dot + letter (`x@abdm.com` is not an ABHA address).
    "abha_address": re.compile(
        r"(?a)\b[A-Za-z0-9._-]{2,64}"
        r"@(?:[Aa][Bb][Dd][Mm]|[Ss][Bb][Xx]|[Nn][Dd][Hh][Mm])\b(?![.][A-Za-z])"
    ),
    # UPI ID: local part @ alphabetic handle.
    # `(?a)` gives \b JS's ASCII word-boundary semantics (the local part may
    # begin with a non-word character such as '.' or '-'). The trailing
    # lookahead rejects a following dot + letter so an email hostname
    # (`john@gmail.com`) is never reported as a UPI handle.
    "upi": re.compile(
        r"(?a)\b[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}\b(?![.][A-Za-z])"
    ),
    # +91-prefixed mobile -- the prefix is part of the match; must precede bare.
    # The trailing digit tail is consumed so a glued number cannot hide the
    # number; narrow_fn re-finds the 10-digit mobile after the prefix.
    "mobile91": re.compile(
        r"(?<![A-Za-z0-9])\+91(?:-|" + _WS + r")?[6-9]"
        r"(?:(?:-|" + _WS + r")?[0-9]){9}"
        r"(?:(?:-| )?[0-9])*"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # Bare 10-digit mobile (also catches other grouped 10-digit numbers).
    # The trailing digit tail is consumed so a glued number cannot hide the
    # number; narrow_fn re-finds the 10-digit mobile.
    "mobile": re.compile(
        r"(?<![A-Za-z0-9])(?<![0-9][ -])[6-9](?:(?:-|" + _WS + r")?[0-9]){9}"
        r"(?:(?:-| )?[0-9])*"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # ABHA number: official 14-digit grouping and legacy 16-digit grouping.
    # The trailing digit tail is consumed so a glued number cannot hide the
    # number; narrow_fn re-finds the 14/16-digit form (longest wins).
    "abha": re.compile(
        r"(?<![A-Za-z0-9])(?:[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{2}|"
        r"[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4})"
        r"(?:(?:-| )?[0-9])*"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # IFSC: four letters, 0, six alphanumerics (case-insensitive, like PAN).
    "ifsc": re.compile(
        r"(?<![A-Za-z0-9_])[A-Za-z]{4}0[A-Za-z0-9]{6}(?![A-Za-z0-9_])"
    ),
    # Passport: one letter + seven digits.
    "passport": re.compile(r"(?<![A-Za-z0-9])[A-Za-z][0-9]{7}(?![A-Za-z0-9])"),
    # Voter ID / EPIC: three letters + seven digits.
    "voter_id": re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{3}[0-9]{7}(?![A-Za-z0-9])"),
    # Driving licence: SS RTO YYYY NNNNNNN (optional separators).
    "driving_licence": re.compile(
        r"(?<![A-Za-z0-9])[A-Za-z]{2}(?:-|" + _WS + r")?[0-9]{2}"
        r"(?:-|" + _WS + r")?[0-9]{4}"
        r"(?:-|" + _WS + r")?[0-9]{7}(?![A-Za-z0-9])"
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
    "din": re.compile(r"(?<![A-Za-z0-9])[0-9]{8}(?![A-Za-z0-9])(?![ -]?[0-9])"),
    # Landline: optional +91, STD code, separator, 6-8 digit subscriber.
    "landline": re.compile(
        r"(?<![A-Za-z0-9+])(?<![0-9][ -])(?:\+?91(?:-|" + _WS + r")?)?"
        r"(?:\([0-9]{2,5}\)|[0-9]{2,5})(?:-|" + _WS + r")"
        r"[0-9]{3,4}(?:-|" + _WS + r")?[0-9]{3,4}"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # Residential address heuristic: bounded house/locality + street cue
    # + optional locality and 6-digit PIN.  Context required.
    # `(?ai)` makes case-folding ASCII-only, matching JS /i for ASCII cues;
    # `_WS` keeps whitespace identical to JS \s.
    "address": re.compile(
        r"(?ai)(?<![A-Za-z0-9])"
        r"(?:(?:(?:Flat|House|Plot|Door|Shop|Unit|Apt|Apartment)[ \t]+)?"
        r"[0-9]{1,4}(?:st|nd|rd|th)?[A-Za-z]?(?:,|" + _WS + r")+)?"
        r"(?:" + ADDRESS_WORD + r"(?:,|" + _WS + r")+){0,5}?"
        r"(?:Road|Rd|Street|St|Lane|Nagar|Colony|Sector|Phase|Block|Village|"
        r"Tehsil|District|Taluk|Apartment|Apartments|Flats?|Building|Marg|"
        r"Chowk|Park|Society|Layout|Extension|Cross|Residency|Heights|"
        r"Enclave|Vihar)"
        r"(?![A-Za-z])"
        r"(?:(?:,|" + _WS + r")+(?:" + ADDRESS_WORD + r"|"
        r"[0-9]{1,4}(?:st|nd|rd|th)?[A-Za-z]?(?![0-9A-Za-z]))){0,4}"
    ),
    # PIN code: six digits, leading 1-8.  Context required.
    "pincode": re.compile(
        r"(?<![A-Za-z0-9])[1-8][0-9]{5}(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
    # Name heuristic: two to four capitalised Latin or Indic-script words.
    # Context required; single-word names are left to the optional NER
    # adapter.
    "name": re.compile(
        r"(?<![" + NAME_BOUNDARY_CLASS + r"])"
        + NAME_TOKEN
        + r"(?:[ \t]+" + NAME_TOKEN + r"){1,3}"
        + r"(?![" + NAME_BOUNDARY_CLASS + r"])"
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
    "bank": re.compile(
        r"(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){8,}"
        r"(?![A-Za-z0-9])(?![ -]?[0-9])"
    ),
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
    "name": (
        "name", "full name", "customer name", "patient name", "employee name",
        "naam", "नाम", "नाव", "নাম", "નામ", "ਨਾਮ", "ନାମ", "பெயர்", "పేరు",
        "ಹೆಸರು", "പേര്", "പേര്\u200d", "mr", "mrs", "ms", "miss", "dr", "shri", "smt", "sri",
        "kumari", "prof",
    ),
    "address": (
        "address", "addr", "residence", "residential", "mailing address",
        "home address", "permanent address", "correspondence address",
        "pata", "पता", "निवास",
    ),
}

# Explicit non-PII labels that disqualify a shape-only candidate when no
# positive context keyword for the class is present.  A number under an
# "order id", "tracking reference", "timestamp" or "SKU" label is not a
# bank account, mobile number or IFSC code merely because its shape fits.
NEGATIVE_CONTEXT = {
    "bank": (
        "order", "order id", "order_id", "order number",
        "tracking", "tracking number", "tracking reference",
        "reference", "timestamp", "ts", "epoch",
        "sku", "batch", "batch identifier", "lot", "shipment lot",
        "utr", "ticket",
    ),
    "mobile": (
        "order", "order id", "order_id", "order number",
        "tracking", "tracking number", "tracking reference",
        "reference", "timestamp", "ts", "epoch",
        "sku", "batch", "lot", "ticket", "log",
    ),
    "ifsc": (
        "sku", "item code", "product code", "part number", "catalog",
        "order", "order id", "order_id", "batch",
    ),
    "abha": ("batch", "batch identifier", "lot", "reference", "tracking"),
}

# A negative label is a preceding field/key/header ("Order ID <value>",
# `"ts": <value>`, a CSV header).  Looking only to the left avoids
# suppressing a real identifier merely because an unrelated "reference" or
# "order" follows it in the sentence.  The lookbehind spans a short CSV
# header plus one or two rows; positive context still uses CONTEXT_WINDOW.
NEGATIVE_CONTEXT_LOOKBEHIND = 64

# Documentation/example phrases that do not vouch for a PAN whose holder
# character is already invalid (for example the canonical ABCDE1234F).
DOCUMENTATION_CONTEXT = {
    "pan": (
        "pan format", "pan example", "example pan", "sample pan",
        "dummy pan", "format example", "training slide",
    ),
}

# Context that says a checksum-failing card/Aadhaar-shaped run should be
# rejected rather than reinterpreted as a bank account.
INVALID_FALLBACK_CONTEXT = {
    "aadhaar": ("aadhaar", "adhaar", "आधार", "uidai"),
    "creditcard": (
        "card", "credit card", "debit card", "creditcard",
        "visa", "mastercard", "rupay",
    ),
}

# Classes that are accepted only when a context keyword is present in the
# match window. This keeps ambiguous shapes (8-digit DIN, 6-digit PIN,
# dates, short references, names) from matching arbitrary text.
CONTEXT_REQUIRED = frozenset(
    ("din", "iec", "utr", "landline", "pincode", "name", "address")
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
    "address": "<ADDRESS>",
    "pincode": "<PINCODE>",
    "name": "<PERSON_NAME>",
    "utr": "<UTR>",
    "bank": "<BANK_ACCOUNT>",
}
