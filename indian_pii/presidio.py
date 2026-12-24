"""Optional Presidio integration.

Presidio is not a dependency of this package. Install the extra and call
``build_recognizers`` to get one ``PatternRecognizer`` per identifier class:

    pip install "indian-pii-recognizers[presidio]"

    from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
    from presidio_analyzer.nlp_engine import NoOpNlpEngine
    from indian_pii.presidio import build_recognizers

    registry = RecognizerRegistry(
        recognizers=build_recognizers(), supported_languages=["en"]
    )
    engine = AnalyzerEngine(
        registry=registry,
        nlp_engine=NoOpNlpEngine(
            [{"lang_code": "en", "model_name": "noop"}]
        ),
        supported_languages=["en"],
    )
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
with an existing taxonomy.  Detection, validation, context gating, overlap
resolution and strength classification all come from the core ``detect``
implementation; the Presidio recognizers do not maintain separate regexes or
a second context vocabulary.

Every accepted result preserves the core metadata in
``RecognizerResult.recognition_metadata[RESULT_METADATA_KEY]`` (match
strength, checksum validation status, canonical value, taxonomy entity type
and category). ``get_match_metadata(result)`` is a typed companion accessor.
``score`` is derived from match strength only and is never used to represent
checksum validation.

Input is normalised exactly like ``detect`` (shared module): the recognizers
scan an ASCII-normalised copy of the text, so Devanagari / Arabic-Indic /
fullwidth numerals match their ASCII spellings. ``normalize_digits`` is a
1:1 per-character map — same length, same offsets — so the returned result
offsets are valid against the caller's original string, and the metadata's
canonical value is computed from the matched value exactly as in core.
"""

import inspect
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .detect import _detect
from .normalization import collapse_whitespace, normalize_digits, strip_whitespace
from .patterns import CLASSES, REGEX
from .recognizers import RECOGNIZER_BY_CLASS
from .taxonomy import PRESIDIO_BUILTIN_OVERLAPS
from .validators import canonicalize

_CLASS_SET = frozenset(CLASSES)

# Namespaced key used in Presidio's standard ``recognition_metadata`` dict.
RESULT_METADATA_KEY = "indian_pii"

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


@dataclass(frozen=True)
class IndianPIIMatchMetadata:
    """Core metadata preserved alongside a Presidio ``RecognizerResult``."""

    data_class: str
    entity_type: str
    presidio_entity_type: str
    category: str
    strength: str
    validated: bool
    canonical: str
    placeholder: str

    @property
    def checksum_validated(self):
        """Explicit alias for the core contract's ``validated`` field."""
        return self.validated


def get_match_metadata(result):
    """Return ``IndianPIIMatchMetadata`` for an Indian-PII Presidio result.

    Checksum/strength/canonical metadata is stored in
    ``result.recognition_metadata[RESULT_METADATA_KEY]`` so that it survives
    the real ``AnalyzerEngine``. Returns ``None`` for results from other
    recognizers or objects that do not carry the metadata (for example the
    anonymizer's stripped result objects).
    """
    metadata = getattr(result, "recognition_metadata", None)
    if not isinstance(metadata, Mapping):
        return None
    data = metadata.get(RESULT_METADATA_KEY)
    if not isinstance(data, Mapping):
        return None
    try:
        return IndianPIIMatchMetadata(
            data_class=data["data_class"],
            entity_type=data["entity_type"],
            presidio_entity_type=data["presidio_entity_type"],
            category=data["category"],
            strength=data["strength"],
            validated=bool(data["validated"]),
            canonical=data["canonical"],
            placeholder=data["placeholder"],
        )
    except (KeyError, TypeError, ValueError):
        return None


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
    return tuple(RECOGNIZER_BY_CLASS[klass].context_keywords)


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
    weak_score=None,
):
    """A list of Presidio ``PatternRecognizer`` instances, one per class.

    Parameters:
    - ``language`` / ``score``: Presidio language and confidence score for a
      core ``"strong"`` match. Scores are derived from core match strength only;
      checksum validation is preserved separately in metadata.
    - ``weak_score``: confidence score for a core ``"weak"`` match; defaults
      to half of ``score``.
    - ``classes`` / ``exclude``: optionally enable only a subset of classes
      or disable specific classes. Selection preserves the library's priority
      order; unknown class names raise ``ValueError``.
    - ``context_keywords``: optional mapping ``{class_name: iterable[str]}``
      that replaces the default context keywords for those classes in this
      call only. It controls context-required gating, match strength and the
      context list exposed to Presidio. Other classes keep their defaults.
    - ``entity_map``: optional mapping ``{class_name: entity_type}`` to
      override the default ``IN_<CLASS>`` entity names.

    Detection is performed by the core ``detect`` implementation (with the
    requested selection and context overrides), so validation, context gating,
    overlapping-span resolution, digit normalisation and offsets are identical
    to the native API. Each recognizer then filters the core results to its own
    class and attaches the shared metadata.
    """
    selected = _normalize_selection(classes, exclude)
    context_overrides = _normalize_context_overrides(context_keywords)
    entity_overrides = _normalize_entity_map(entity_map)
    if not selected:
        return []
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not (0 <= score <= 1):
        raise ValueError("score must be a number between 0 and 1")
    if weak_score is None:
        weak_score = score * 0.5
    elif (
        not isinstance(weak_score, (int, float))
        or isinstance(weak_score, bool)
        or not (0 <= weak_score <= 1)
    ):
        raise ValueError("weak_score must be a number between 0 and 1")
    try:
        import presidio_analyzer
        from presidio_analyzer import Pattern, PatternRecognizer, RecognizerResult
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImportError(
            'Presidio is optional: pip install "indian-pii-recognizers[presidio]"'
        ) from exc

    explanation_cls = getattr(presidio_analyzer, "AnalysisExplanation", None)
    selected_classes = tuple(klass for klass in CLASSES if klass in selected)
    entity_by_class = {
        klass: entity_overrides.get(
            klass, RECOGNIZER_BY_CLASS[klass].entity_type
        )
        for klass in selected_classes
    }
    priority_by_class = {klass: index for index, klass in enumerate(CLASSES)}
    init_accepts_flags = (
        "global_regex_flags"
        in inspect.signature(PatternRecognizer.__init__).parameters
    )

    class _IndianRecognizer(PatternRecognizer):
        def __init__(
            self,
            data_class,
            entity,
            name,
            regex,
            context,
            recognizer_score,
            recognizer_weak_score,
        ):
            spec = RECOGNIZER_BY_CLASS[data_class]
            init_kwargs = dict(
                supported_entity=entity,
                name=name,
                patterns=[
                    Pattern(name=name, regex=regex, score=recognizer_score)
                ],
                supported_language=language,
                context=list(context),
            )
            if init_accepts_flags:
                # Core patterns are compiled with their own flags; Presidio's
                # default IGNORECASE/DOTALL/MULTILINE would otherwise change
                # semantics (for example the capitalised-name heuristic).
                init_kwargs["global_regex_flags"] = 0
            super().__init__(**init_kwargs)
            self.data_class = data_class
            self.entity_type = entity
            self.taxonomy_entity_type = spec.entity_type
            self.context_keywords = tuple(context)
            self.context_required = spec.context_required
            self.checksum_validated = spec.checksum_validated
            self.category = spec.category
            self.placeholder = spec.placeholder
            self._checker = spec.validator
            self._klass = data_class
            self._context_required = self.context_required
            self._selected_classes = selected_classes
            self._entity_by_class = entity_by_class
            self._context_overrides = context_overrides
            self._priority = priority_by_class[data_class]
            self._score = float(recognizer_score)
            self._weak_score = float(recognizer_weak_score)
            self._pattern_regex = regex
            self._result_cls = RecognizerResult
            self._explanation_cls = explanation_cls

        def validate_result(self, pattern_text):
            """Structural/check-digit validation for direct Presidio callers."""
            if self._checker is None:
                return True
            return bool(self._checker(normalize_digits(pattern_text)))

        def _requested_classes(self, entities):
            if entities is None:
                return self._selected_classes
            if isinstance(entities, str):
                entity_names = {entities}
            else:
                try:
                    entity_names = set(entities)
                except TypeError:
                    return ()
            return tuple(
                klass
                for klass in self._selected_classes
                if self._entity_by_class[klass] in entity_names
            )

        def _make_result(self, ident, result_score, metadata):
            explanation = None
            if self._explanation_cls is not None:
                pattern = self.patterns[0] if self.patterns else None
                explanation = self._explanation_cls(
                    recognizer=self.name,
                    original_score=result_score,
                    pattern_name=pattern.name if pattern is not None else self.name,
                    pattern=self._pattern_regex,
                    validation_result=(
                        ident.validated if self.checksum_validated else None
                    ),
                    textual_explanation=(
                        f"Detected by core indian_pii {self.data_class} "
                        f"recognizer (strength={ident.strength})"
                    ),
                )
            try:
                return self._result_cls(
                    entity_type=self.entity_type,
                    start=ident.start,
                    end=ident.end,
                    score=result_score,
                    analysis_explanation=explanation,
                    recognition_metadata=metadata,
                )
            except TypeError:
                # Older Presidio RecognizerResult without keyword metadata.
                result = self._result_cls(
                    self.entity_type, ident.start, ident.end, result_score
                )
                result.analysis_explanation = explanation
                result.recognition_metadata = metadata
                return result

        def analyze(self, text, entities=None, nlp_artifacts=None, regex_flags=None):
            requested = self._requested_classes(entities)
            if self.data_class not in requested:
                return []
            # Later-priority classes cannot claim a span before this class, so
            # scanning only the requested classes up to this priority yields
            # exactly the same matches as a full core detect() call.
            eligible = tuple(
                klass
                for klass in requested
                if priority_by_class[klass] <= self._priority
            )
            identifiers = _detect(
                text,
                classes=eligible,
                context_keywords=self._context_overrides,
            )
            results = []
            for ident in identifiers:
                if ident.data_class != self.data_class:
                    continue
                metadata_values = {
                    "data_class": ident.data_class,
                    "entity_type": self.taxonomy_entity_type,
                    "presidio_entity_type": self.entity_type,
                    "category": ident.category,
                    "strength": ident.strength,
                    "validated": ident.validated,
                    "checksum_validated": ident.validated,
                    "canonical": canonicalize(ident.data_class, ident.text),
                    "placeholder": self.placeholder,
                }
                recognition_metadata = {
                    RESULT_METADATA_KEY: metadata_values,
                    getattr(
                        self._result_cls,
                        "IS_SCORE_ENHANCED_BY_CONTEXT_KEY",
                        "is_score_enhanced_by_context",
                    ): True,
                }
                name_key = getattr(
                    self._result_cls, "RECOGNIZER_NAME_KEY", "recognizer_name"
                )
                recognition_metadata[name_key] = self.name
                result_score = (
                    self._score if ident.strength == "strong" else self._weak_score
                )
                results.append(
                    self._make_result(ident, result_score, recognition_metadata)
                )
            return results

    recognizers = []
    for klass in selected_classes:
        spec = RECOGNIZER_BY_CLASS[klass]
        entity = entity_by_class[klass]
        context = _context_for(klass, context_overrides)
        recognizers.append(
            _IndianRecognizer(
                klass,
                entity,
                f"Indian {klass} Recognizer",
                REGEX[klass].pattern,
                context,
                score,
                weak_score,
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
    weak_score=None,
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
        weak_score=weak_score,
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
