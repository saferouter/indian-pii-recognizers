"""Identifier classes, regex shapes and placeholder labels.

Priority order matters: it is the order spans are claimed, so a broad rule
(bank accounts) can never swallow a narrower one (a card number), and the
email rule claims an address before the UPI rule sees it.

The shapes are deliberately broad. A match is accepted only when its
check digit (where one exists) also passes -- see ``detect``.
"""

import re

CLASSES = (
    "email",
    "creditcard",
    "aadhaar",
    "gstin",
    "pan",
    "upi",
    "mobile91",
    "mobile",
    "abha",
    "ifsc",
    "bank",
)

REGEX = {
    # Standard email shape.
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    # 13-19 digits, contiguous or space/hyphen grouped; Luhn decides.
    "creditcard": re.compile(r"\b\d(?:[ -]?\d){12,18}\b"),
    # Aadhaar: leading digit 2-9, optionally space-grouped; Verhoeff decides.
    "aadhaar": re.compile(r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b"),
    # GSTIN: state + PAN + entity + reserved + check character.
    "gstin": re.compile(r"\b\d{2}[A-Za-z]{5}\d{4}[A-Za-z][1-9A-Z][A-Z0-9][A-Za-z0-9]\b"),
    # PAN: five letters, four digits, one letter.
    "pan": re.compile(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b"),
    # UPI ID: local part @ alphabetic handle.
    "upi": re.compile(r"\b[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}\b"),
    # +91-prefixed mobile -- the prefix is part of the match; must precede bare.
    "mobile91": re.compile(r"\+91[\-\s]?[6-9](?:[\-\s]?\d){9}\b"),
    # Bare 10-digit mobile (also catches other grouped 10-digit numbers).
    "mobile": re.compile(r"\b[6-9](?:[\-\s]?\d){9}\b"),
    # ABHA: grouped 14-digit shape.
    "abha": re.compile(r"\b\d{2}-\d{4}-\d{4}-\d{4}-\d{2}\b"),
    # IFSC: four letters, 0, six alphanumerics.
    "ifsc": re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
    # Bank accounts: 9-18 digits, contiguous or space/hyphen grouped.
    "bank": re.compile(r"\b\d(?:[ -]?\d){8,17}\b"),
}

PLACEHOLDERS = {
    "email": "<EMAIL_ADDRESS>",
    "creditcard": "<CREDIT_CARD>",
    "aadhaar": "<AADHAAR>",
    "gstin": "<GSTIN>",
    "pan": "<PAN>",
    "upi": "<UPI_ID>",
    "mobile91": "<PHONE_NUMBER>",
    "mobile": "<PHONE_NUMBER>",
    "abha": "<ABHA_NUMBER>",
    "ifsc": "<IFSC_CODE>",
    "bank": "<BANK_ACCOUNT>",
}
