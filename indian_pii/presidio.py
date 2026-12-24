"""Optional Presidio integration.

Presidio is not a dependency of this package. Install the extra and call
``build_recognizers`` to get one ``PatternRecognizer`` per identifier class:

    pip install "indian-pii-recognizers[presidio]"

    from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
    from indian_pii.presidio import build_recognizers

    registry = RecognizerRegistry(recognizers=build_recognizers())
    engine = AnalyzerEngine(registry=registry)
    engine.analyze(text="PAN ABCDE1234F", language="en")

Or add the recognizers to an existing registry and suppress Presidio's
overlapping built-ins (email, cards, phone, IBAN and Indian identifiers):

    from indian_pii.presidio import register_recognizers

    added = register_recognizers(
        registry,
        classes=["pan", "aadhaar", "email", "mobile91"],
        suppress_builtin_overlaps=True,
    )

Each recognizer reports an entity named ``IN_<CLASS>`` (for example
``IN_PAN``).  ``entity_map`` can rename individual entities when integrating
with an existing taxonomy.  Classes with a public check digit (Aadhaar, cards,
GSTIN) and the structural validators are applied before a result is accepted.
``context_keywords`` overrides the shared keyword list for selected classes in
one builder/registration call; context-required classes (DIN, PIN code, DOB,
name, address, ...) are gated with those effective keywords.

Input is normalised exactly like ``detect`` (shared module): the recognizers
scan an ASCII-normalised copy of the text, so Devanagari / Arabic-Indic /
fullwidth numerals match their ASCII spellings. ``normalize_digits`` is a
1:1 per-character map — same length, same offsets — so the returned result
offsets are valid against the caller's original string, and the reported
entity value is the caller's own spelling.
"""

import inspect
from collections.abc import Iterable, Mapping

from .normalization import collapse_whitespace, normalize_digits, strip_whitespace
from .patterns import CLASSES, CONTEXT_REQUIRED, CONTEXT_WINDOW, REGEX
from .recognizers import RECOGNIZER_BY_CLASS, has_context
from .taxonomy import PRESIDIO_BUILTIN_OVERLAPS

_CLASS_SET = frozenset(CLASSES)

# Presidio's built-in context lists predate this library's shared context
# table. Keep the historical entries and union in any shared keywords so
# Presidio context scoring sees both vocabularies.
_HISTORICAL_CONTEXT = {
    "email": ("email", "mail", "address"),
    "creditcard": ("card", "credit", "payment", "visa", "mastercard"),
    "aadhaar": ("aadhaar", "aadhar", "uidai", "identity"),
    "gstin": ("gst", "gstin", "tax"),
    "pan": ("pan", "tax", "permanent account"),
    "upi": ("upi", "payment", "vpa"),
    "mobile91": ("phone", "mobile", "contact", "whatsapp"),
    "mobile": ("phone", "mobile", "contact"),
    "abha": ("abha", "health", "patient"),
    "ifsc": ("ifsc", "bank", "branch"),
    "bank": ("account", "bank", "ifsc", "payment"),
}

_CONTEXT = {}
for _klass in CLASSES:
    _words = list(_HISTORICAL_CONTEXT.get(_klass, ()))
    for _word in RECOGNIZER_BY_CLASS[_klass].context_keywords:
        if _word not in _words:
            _words.append(_word)
    if _words:
        _CONTEXT[_klass] = tuple(_words)

_CHECKERS = {
    klass: spec.validator
    for klass, spec in RECOGNIZER_BY_CLASS.items()
    if spec.validator is not None
}

# Default class names of Presidio's built-in recognizers that overlap this
# library's entities. The module check below also catches renamed/custom
# subclasses shipped by presidio-analyzer itself.
_BUILTIN_RECOGNIZER_NAMES = frozenset(
    (
        "EmailRecognizer",
        "CreditCardRecognizer",
        "PhoneRecognizer",
        "IbanRecognizer",
        "InAadhaarRecognizer",
        "InGstinRecognizer",
        "InPanRecognizer",
        "InPassportRecognizer",
        "InVoterRecognizer",
    )
)


def _normalize_selection(classes, exclude):
    if classes is None:
        selected = set(CLASSES)
    else:
        if isinstance(classes, str):
            raise TypeError("classes: must be an iterable of class names")
        try:
            selected = set(classes)
        except TypeError:
            raise TypeError("classes: must be an iterable of class names") from None
        unknown = sorted(str(name) for name in selected if name not in _CLASS_SET)
        if unknown:
            raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    if exclude is not None:
        if isinstance(exclude, str):
            raise TypeError("exclude: must be an iterable of class names")
        try:
            excluded = set(exclude)
        except TypeError:
            raise TypeError("exclude: must be an iterable of class names") from None
        unknown = sorted(str(name) for name in excluded if name not in _CLASS_SET)
        if unknown:
            raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
        selected -= excluded
    return selected


def _normalize_context_overrides(context_keywords):
    if context_keywords is None:
        return {}
    if not isinstance(context_keywords, Mapping):
        raise TypeError(
            "context_keywords: must be a mapping of class name to an iterable of strings"
        )
    unknown = sorted(str(name) for name in context_keywords if name not in _CLASS_SET)
    if unknown:
        raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    overrides = {}
    for klass, words in context_keywords.items():
        if isinstance(words, str):
            raise TypeError(
                f"context_keywords[{klass!r}]: must be an iterable of strings, not a string"
            )
        if not isinstance(words, Iterable):
            raise TypeError(
                f"context_keywords[{klass!r}]: must be an iterable of strings"
            )
        normalized = []
        for word in words:
            if not isinstance(word, str):
                raise TypeError(
                    f"context_keywords[{klass!r}]: every keyword must be a string"
                )
            word = collapse_whitespace(word)
            if not word:
                raise ValueError(
                    f"context_keywords[{klass!r}]: keywords must be non-empty"
                )
            normalized.append(word)
        overrides[klass] = tuple(normalized)
    return overrides


def _normalize_entity_map(entity_map):
    if entity_map is None:
        return {}
    if not isinstance(entity_map, Mapping):
        raise TypeError("entity_map: must be a mapping of class name to entity type")
    unknown = sorted(str(name) for name in entity_map if name not in _CLASS_SET)
    if unknown:
        raise ValueError(f"unknown identifier class(es): {', '.join(unknown)}")
    overrides = {}
    for klass, entity in entity_map.items():
        if not isinstance(entity, str):
            raise TypeError(
                f"entity_map[{klass!r}]: entity type must be a string"
            )
        entity = strip_whitespace(entity)
        if not entity:
            raise ValueError(
                f"entity_map[{klass!r}]: entity type must be non-empty"
            )
        overrides[klass] = entity
    return overrides


def _context_for(klass, overrides):
    if klass in overrides:
        return overrides[klass]
    return tuple(_CONTEXT.get(klass, ()))


def _recognizer_entities(recognizer):
    entities = getattr(recognizer, "supported_entities", None)
    if entities is None:
        single = getattr(recognizer, "supported_entity", None)
        entities = [single] if single else []
    return {entity for entity in entities if isinstance(entity, str)}


def _is_builtin_recognizer(recognizer):
    cls = type(recognizer)
    module = getattr(cls, "__module__", "") or ""
    if module == "presidio_analyzer" or module.startswith("presidio_analyzer."):
        return True
    return cls.__name__ in _BUILTIN_RECOGNIZER_NAMES


def _remove_builtin_overlaps(registry, target_entities, language):
    existing = getattr(registry, "recognizers", None)
    if existing is None:
        raise TypeError(
            "registry must expose a recognizers list (a Presidio RecognizerRegistry)"
        )
    kept = []
    removed = []
    for recognizer in list(existing):
        rec_language = getattr(recognizer, "supported_language", None)
        overlaps = _recognizer_entities(recognizer) & target_entities
        if (
            overlaps
            and _is_builtin_recognizer(recognizer)
            and (rec_language is None or rec_language == language)
        ):
            removed.append(recognizer)
        else:
            kept.append(recognizer)
    if removed:
        try:
            existing[:] = kept
        except TypeError:
            registry.recognizers = kept
    return removed


def build_recognizers(
    language="en",
    score=0.5,
    classes=None,
    exclude=None,
    context_keywords=None,
    entity_map=None,
):
    """A list of Presidio ``PatternRecognizer`` instances, one per class.

    Parameters:
    - ``language`` / ``score``: forwarded to Presidio as before.
    - ``classes`` / ``exclude``: optionally enable only a subset of classes
      or disable specific classes. Selection preserves the library's priority
      order; unknown class names raise ``ValueError``.
    - ``context_keywords``: optional mapping ``{class_name: iterable[str]}``
      that replaces the default context keywords for those classes in this
      call only. It controls both context-required gating and the context
      list exposed to Presidio. Other classes keep their defaults.
    - ``entity_map``: optional mapping ``{class_name: entity_type}`` to
      override the default ``IN_<CLASS>`` entity names.
    """
    selected = _normalize_selection(classes, exclude)
    context_overrides = _normalize_context_overrides(context_keywords)
    entity_overrides = _normalize_entity_map(entity_map)
    if not selected:
        return []
    try:
        from presidio_analyzer import Pattern, PatternRecognizer
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImportError(
            'Presidio is optional: pip install "indian-pii-recognizers[presidio]"'
        ) from exc

    base_accepts_entities = (
        "entities" in inspect.signature(PatternRecognizer.analyze).parameters
    )

    class _IndianRecognizer(PatternRecognizer):
        def __init__(
            self,
            data_class,
            entity,
            name,
            regex,
            checker,
            context,
            recognizer_score,
        ):
            super().__init__(
                supported_entity=entity,
                name=name,
                patterns=[
                    Pattern(name=name, regex=regex, score=recognizer_score)
                ],
                supported_language=language,
                context=list(context),
            )
            self.data_class = data_class
            self.entity_type = entity
            self.context_keywords = tuple(context)
            self.context_required = data_class in CONTEXT_REQUIRED
            self.checksum_validated = RECOGNIZER_BY_CLASS[
                data_class
            ].checksum_validated
            self.category = RECOGNIZER_BY_CLASS[data_class].category
            self.placeholder = RECOGNIZER_BY_CLASS[data_class].placeholder
            self._checker = checker
            self._klass = data_class
            self._context_required = self.context_required
            self._base_accepts_entities = base_accepts_entities

        def validate_result(self, pattern_text):
            if self._checker is None:
                return True
            return self._checker(pattern_text)

        def analyze(self, text, entities=None, nlp_artifacts=None, regex_flags=None):
            # Scan the normalised copy (1c-7): without this, a raw
            # Devanagari-digit Aadhaar or fullwidth card number was
            # invisible here while detect() found it. The map is 1:1 per
            # character, so the result offsets remain valid against the
            # caller's original text.
            normalized = normalize_digits(text)
            if self._base_accepts_entities:
                if entities is None:
                    entities = list(getattr(self, "supported_entities", []))
                results = super().analyze(
                    normalized, entities, nlp_artifacts, regex_flags
                )
            else:
                # Older Presidio / contract stubs without the entities arg.
                results = super().analyze(normalized, nlp_artifacts, regex_flags)
            if not self._context_required:
                return results
            # Context-required shapes (DIN, PIN code, DOB, name, address,
            # ...) must not surface in Presidio just because an arbitrary
            # 8-digit or 6-digit run matches.
            filtered = []
            for result in results:
                raw = normalized[result.start:result.end]
                if not self.validate_result(raw):
                    continue
                window = normalized[
                    max(0, result.start - CONTEXT_WINDOW):
                    min(len(normalized), result.end + CONTEXT_WINDOW)
                ]
                if has_context(self._klass, window, self.context_keywords):
                    filtered.append(result)
            return filtered

    recognizers = []
    for klass in CLASSES:
        if klass not in selected:
            continue
        spec = RECOGNIZER_BY_CLASS[klass]
        entity = entity_overrides.get(klass, spec.entity_type)
        context = _context_for(klass, context_overrides)
        recognizers.append(
            _IndianRecognizer(
                klass,
                entity,
                f"Indian {klass} Recognizer",
                REGEX[klass].pattern,
                _CHECKERS.get(klass),
                context,
                score,
            )
        )
    return recognizers


def register_recognizers(
    registry,
    language="en",
    score=0.5,
    classes=None,
    exclude=None,
    context_keywords=None,
    entity_map=None,
    suppress_builtin_overlaps=False,
):
    """Register the Indian recognizers into an existing registry.

    Returns the list of added recognizers. By default all recognizers are
    added without touching anything already in the registry. Set
    ``suppress_builtin_overlaps=True`` to remove Presidio's overlapping
    built-in recognizers (email, card, phone, IBAN and the built-in Indian
    Aadhaar/GSTIN/PAN/Passport/Voter recognizers) for the same language and
    the selected entities, preventing duplicate findings. Custom recognizers
    and built-ins for non-overlapping entities are left untouched.
    """
    recognizers = build_recognizers(
        language=language,
        score=score,
        classes=classes,
        exclude=exclude,
        context_keywords=context_keywords,
        entity_map=entity_map,
    )
    if suppress_builtin_overlaps and recognizers:
        target_entities = set()
        for recognizer in recognizers:
            target_entities.update(_recognizer_entities(recognizer))
            klass = getattr(recognizer, "data_class", None)
            if klass is not None:
                target_entities.update(PRESIDIO_BUILTIN_OVERLAPS.get(klass, ()))
        _remove_builtin_overlaps(registry, target_entities, language)
    add_recognizer = getattr(registry, "add_recognizer", None)
    if callable(add_recognizer):
        for recognizer in recognizers:
            add_recognizer(recognizer)
    else:
        existing = getattr(registry, "recognizers", None)
        if existing is None:
            raise TypeError(
                "registry must expose add_recognizer or a recognizers list"
            )
        existing.extend(recognizers)
    return recognizers
