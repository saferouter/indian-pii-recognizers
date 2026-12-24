"""Common entity taxonomy shared by Python, JavaScript and Presidio.

Every recognizer has one canonical class name (used by the existing Python
and JavaScript APIs), one normalised entity type (``IN_<CLASS>``, matching
the historical Presidio adapter names), and one category.  Keeping this in
one module prevents the Python patterns, JavaScript recognizers and Presidio
adapter from growing separate vocabularies.
"""

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class EntityDefinition:
    """Canonical metadata for one identifier class."""

    data_class: str
    entity_type: str
    category: str
    description: str


# Ordered definitions for documentation and serialisation.
ENTITY_DEFINITIONS: Tuple[EntityDefinition, ...] = (
    EntityDefinition("email", "IN_EMAIL", "contact", "Email address"),
    EntityDefinition("creditcard", "IN_CREDITCARD", "financial", "Payment card number (Luhn checked)"),
    EntityDefinition("aadhaar", "IN_AADHAAR", "identity", "Aadhaar UID (Verhoeff checked)"),
    EntityDefinition("gstin", "IN_GSTIN", "tax_business", "GST identification number (mod-36 checked)"),
    EntityDefinition("pan", "IN_PAN", "tax_business", "Permanent Account Number"),
    EntityDefinition("abha_address", "IN_ABHA_ADDRESS", "healthcare", "ABHA address (name@abdm / @sbx)"),
    EntityDefinition("upi", "IN_UPI", "financial", "UPI ID / VPA"),
    EntityDefinition("mobile91", "IN_MOBILE91", "contact", "+91-prefixed Indian mobile number"),
    EntityDefinition("mobile", "IN_MOBILE", "contact", "Bare Indian mobile number"),
    EntityDefinition("abha", "IN_ABHA", "healthcare", "ABHA / Health ID number"),
    EntityDefinition("ifsc", "IN_IFSC", "financial", "IFSC bank branch code"),
    EntityDefinition("passport", "IN_PASSPORT", "identity", "Indian passport number"),
    EntityDefinition("voter_id", "IN_VOTER_ID", "identity", "Voter ID / EPIC number"),
    EntityDefinition("driving_licence", "IN_DRIVING_LICENCE", "identity", "Indian driving licence number"),
    EntityDefinition("cin", "IN_CIN", "tax_business", "Corporate Identification Number (MCA)"),
    EntityDefinition("llpin", "IN_LLPIN", "tax_business", "LLP Identification Number (MCA)"),
    EntityDefinition("tan", "IN_TAN", "tax_business", "Tax Deduction and Collection Account Number"),
    EntityDefinition("iec", "IN_IEC", "tax_business", "Import Export Code (context required)"),
    EntityDefinition("din", "IN_DIN", "tax_business", "Director Identification Number (context required)"),
    EntityDefinition("landline", "IN_LANDLINE", "contact", "Indian landline number (context required)"),
    EntityDefinition("dob", "IN_DOB", "personal", "Date of birth (context required)"),
    EntityDefinition("pincode", "IN_PINCODE", "personal", "Indian postal PIN code (context required)"),
    EntityDefinition("name", "IN_NAME", "personal", "Indian person name (heuristic, context required)"),
    EntityDefinition("address", "IN_ADDRESS", "personal", "Indian residential address (heuristic, context required)"),
    EntityDefinition("utr", "IN_UTR", "financial", "Financial transaction reference / UTR (context required)"),
    EntityDefinition("bank", "IN_BANK", "financial", "Bank account number"),
)

ENTITY_TAXONOMY: Dict[str, EntityDefinition] = {
    definition.data_class: definition for definition in ENTITY_DEFINITIONS
}

# Normalised entity type for each class: {'pan': 'IN_PAN', ...}.
ENTITY_TYPES: Dict[str, str] = {
    data_class: definition.entity_type for data_class, definition in ENTITY_TAXONOMY.items()
}

# Category names for grouping/output.
CATEGORIES: Tuple[str, ...] = tuple(
    dict.fromkeys(definition.category for definition in ENTITY_DEFINITIONS)
)

# Entity names Presidio ships built in that overlap this library's classes.
# Used by the Presidio adapter to suppress duplicate detections.
PRESIDIO_BUILTIN_OVERLAPS: Dict[str, Tuple[str, ...]] = {
    "email": ("EMAIL_ADDRESS",),
    "creditcard": ("CREDIT_CARD",),
    "aadhaar": ("IN_AADHAAR",),
    "gstin": ("IN_GSTIN",),
    "pan": ("IN_PAN",),
    "mobile91": ("PHONE_NUMBER",),
    "mobile": ("PHONE_NUMBER",),
    "landline": ("PHONE_NUMBER",),
    "upi": ("EMAIL_ADDRESS",),
    "ifsc": ("IBAN_CODE",),
    "passport": ("IN_PASSPORT",),
    "voter_id": ("IN_VOTER",),
}


def entity_type_for(data_class: str) -> str:
    """Return the normalised ``IN_<CLASS>`` entity type for a class."""
    try:
        return ENTITY_TAXONOMY[data_class].entity_type
    except KeyError:
        raise KeyError(f"unknown identifier class: {data_class}") from None
