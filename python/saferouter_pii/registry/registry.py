"""Recognizer registry.

Recognizers declare metadata, a regex, optional validator and optional
context hooks. Registration is open: adding a country module only requires
registering more recognizers, never changing the core engine.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple


@dataclass(frozen=True)
class RecognizerSpec:
    """Self-contained declaration of one identifier recognizer."""

    id: str
    entity_type: str
    category: str
    region: str
    countries: Tuple[str, ...]
    sensitivity: str
    description: str
    regex: Any
    placeholder: str
    priority: int
    checksum_validated: bool = False
    context_required: bool = False
    context_keywords: Tuple[str, ...] = ()
    negative_context: Tuple[str, ...] = ()
    negative_exempt: Optional[Callable[[str], bool]] = None
    documentation_context: Tuple[str, ...] = ()
    documentation_predicate: Optional[Callable[[str], bool]] = None
    disqualified_if: Optional[Callable[[str, str, str, str], bool]] = None
    validator: Optional[Callable[[str], bool]] = None
    canonicalizer: Optional[Callable[[str], str]] = None
    strength_fn: Optional[Callable[[str, str], str]] = None
    requires_at: bool = False
    is_business_identifier: bool = False
    aliases: Tuple[str, ...] = ()
    # Optional hook returning extra date-specific (or similar) metadata for
    # each match; merged into the result contract by the engine.
    result_extras: Optional[Callable[[str], Dict[str, Any]]] = None
    # Non-checksum validators may still vouch for the match (e.g. calendar
    # validation for dates); such classes report validated=True.
    reports_validated: bool = False

    def validate(self, raw):
        if self.validator is None:
            return True
        return bool(self.validator(raw))

    def canonical(self, raw):
        if self.canonicalizer is None:
            return str(raw)
        value = self.canonicalizer(raw)
        return None if value is None else str(value)

    def metadata(self):
        """Public, JSON-serialisable taxonomy metadata."""
        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "category": self.category,
            "region": self.region,
            "countries": list(self.countries),
            "sensitivity": self.sensitivity,
            "context_required": self.context_required,
            "checksum_validated": self.checksum_validated,
            "requires_at": self.requires_at,
            "is_business_identifier": self.is_business_identifier,
            "aliases": list(self.aliases),
            "placeholder": self.placeholder,
            "description": self.description,
            "priority": self.priority,
        }


_REGISTRY = {}
_REGISTRATION_ORDER = []
_VALID_REGIONS = ("GLOBAL", "IN", "US", "SG", "EU")
_VALID_CATEGORIES = (
    "identity",
    "financial",
    "tax_business",
    "contact",
    "healthcare",
    "personal",
)


def register_recognizer(spec: RecognizerSpec) -> RecognizerSpec:
    """Register a recognizer declaration (replacing by id is forbidden)."""
    if not isinstance(spec, RecognizerSpec):
        raise TypeError("register_recognizer expects a RecognizerSpec")
    if spec.id in _REGISTRY:
        raise ValueError(f"duplicate recognizer id: {spec.id}")
    if spec.region not in _VALID_REGIONS:
        raise ValueError(f"unknown region for {spec.id}: {spec.region}")
    if spec.category not in _VALID_CATEGORIES:
        raise ValueError(f"unknown category for {spec.id}: {spec.category}")
    if spec.region != "GLOBAL":
        if not spec.countries:
            raise ValueError(f"regional recognizer {spec.id} must declare countries")
    _REGISTRY[spec.id] = spec
    _REGISTRATION_ORDER.append(spec.id)
    return spec


def all_recognizers():
    """Return registered recognizers in deterministic priority order."""
    ordered = sorted(
        (_REGISTRY[rid] for rid in _REGISTRATION_ORDER),
        key=lambda spec: (spec.priority, _REGISTRATION_ORDER.index(spec.id)),
    )
    return tuple(ordered)


def recognizer_by_id(recognizer_id):
    return _REGISTRY[recognizer_id]


def clear_registry_for_tests():  # pragma: no cover - test helper only
    """Clear the registry (only used by isolated registry unit tests)."""
    _REGISTRY.clear()
    _REGISTRATION_ORDER.clear()
