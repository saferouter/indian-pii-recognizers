"""Optional Presidio integration.

Presidio is not a dependency of this package. Install the extra and call
``build_recognizers`` to get one ``PatternRecognizer`` per identifier class:

    pip install "indian-pii-recognizers[presidio]"

    from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
    from indian_pii.presidio import build_recognizers

    registry = RecognizerRegistry(recognizers=build_recognizers())
    engine = AnalyzerEngine(registry=registry)
    engine.analyze(text="PAN ABCDE1234F", language="en")

Each recognizer reports an entity named ``IN_<CLASS>`` (for example
``IN_PAN``). Classes with a public check digit (Aadhaar, cards, GSTIN) are
validated before a result is accepted.
"""

from .patterns import CLASSES, REGEX
from .validators import canonicalize, gstin_valid, luhn_valid, verhoeff_valid

_CONTEXT = {
    "email": ["email", "mail", "address"],
    "creditcard": ["card", "credit", "payment", "visa", "mastercard"],
    "aadhaar": ["aadhaar", "aadhar", "uidai", "identity"],
    "gstin": ["gst", "gstin", "tax"],
    "pan": ["pan", "tax", "permanent account"],
    "upi": ["upi", "payment", "vpa"],
    "mobile91": ["phone", "mobile", "contact", "whatsapp"],
    "mobile": ["phone", "mobile", "contact"],
    "abha": ["abha", "health", "patient"],
    "ifsc": ["ifsc", "bank", "branch"],
    "bank": ["account", "bank", "ifsc", "payment"],
}

_CHECKERS = {
    "aadhaar": lambda s: verhoeff_valid(canonicalize("aadhaar", s)),
    "creditcard": lambda s: luhn_valid(canonicalize("creditcard", s)),
    "gstin": lambda s: gstin_valid(canonicalize("gstin", s)),
}


def build_recognizers(language="en", score=0.5):
    """A list of Presidio ``PatternRecognizer`` instances, one per class."""
    try:
        from presidio_analyzer import Pattern, PatternRecognizer
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImportError(
            'Presidio is optional: pip install "indian-pii-recognizers[presidio]"'
        ) from exc

    class _IndianRecognizer(PatternRecognizer):
        def __init__(self, entity, name, regex, checker, context):
            super().__init__(
                supported_entity=entity,
                name=name,
                patterns=[Pattern(name=name, regex=regex, score=score)],
                supported_language=language,
                context=context,
            )
            self._checker = checker

        def validate_result(self, pattern_text):
            if self._checker is None:
                return True
            return self._checker(pattern_text)

    return [
        _IndianRecognizer(
            f"IN_{klass.upper()}",
            f"Indian {klass} Recognizer",
            REGEX[klass].pattern,
            _CHECKERS.get(klass),
            _CONTEXT.get(klass, []),
        )
        for klass in CLASSES
    ]
