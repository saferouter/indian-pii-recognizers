"""Recognizer registry.

Recognizers declare metadata, a regex, optional validator and optional
context hooks. Registration is open: adding a country module only requires
registering more recognizers, never changing the core engine.
"""

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Callable, Dict, Optional, Tuple
import inspect


@lru_cache(maxsize=None)
def _max_positional(fn):
    """Number of positional parameters a hook accepts, or None if unbounded.

    Results are cached: hook signatures never change at runtime, and the
    engine calls hooks for every candidate match.
    """
    try:
        parameters = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):  # pragma: no cover - defensive
        return None
    for parameter in parameters:
        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            return None
    return sum(
        1
        for parameter in parameters
        if parameter.kind
        in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    )


def call_hook(fn, *args):
    """Call a recognizer hook with the leading arguments it accepts.

    Recognizer hooks are versioned by arity: hooks written against the
    original contract declare fewer positional parameters and receive only
    the leading ones, while hooks that consume the extended contract (the
    engine-supplied match context and/or per-call recognizer options) declare
    additional trailing parameters. The engine therefore always passes the
    full argument list and this adapter trims it per hook, so adding engine
    capabilities never breaks existing recognizer declarations.
    """
    limit = _max_positional(fn)
    if limit is None or limit >= len(args):
        return fn(*args)
    return fn(*args[:limit])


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
    disqualified_if: Optional[Callable[..., bool]] = None
    validator: Optional[Callable[..., bool]] = None
    canonicalizer: Optional[Callable[..., str]] = None
    strength_fn: Optional[Callable[..., str]] = None
    # Optional hook invoked exactly once per detect() call to resolve the
    # recognizer's effective per-call configuration; the returned (complete,
    # ideally immutable) snapshot is then passed to every hook of that
    # recognizer for the whole call, so hook-by-hook resolution can never
    # observe concurrent configuration changes.
    prepare_call: Optional[Callable[..., Any]] = None
    # Optional hook that may narrow a regex match to the identifier actually
    # inside it: ``narrow_fn(raw, {"start", "end", "text"}, options)``
    # returns ``{"start", "end"}`` (absolute offsets into the same text) or a
    # falsy value to reject the match. Used by digit-run recognizers whose
    # greedy match would otherwise absorb a following number (expiry dates,
    # CVVs).
    narrow_fn: Optional[Callable[..., Any]] = None
    requires_at: bool = False
    is_business_identifier: bool = False
    aliases: Tuple[str, ...] = ()
    # Optional hook returning extra date-specific (or similar) metadata for
    # each match; merged into the result contract by the engine.
    result_extras: Optional[Callable[..., Dict[str, Any]]] = None
    # Non-checksum validators may still vouch for the match (e.g. calendar
    # validation for dates); such classes report validated=True.
    reports_validated: bool = False

    def validate(self, raw, options=None):
        if self.validator is None:
            return True
        return bool(call_hook(self.validator, raw, options))

    def canonical(self, raw, options=None):
        if self.canonicalizer is None:
            return str(raw)
        value = call_hook(self.canonicalizer, raw, options)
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
