"""SafeRouter PII Recognizers — Python implementation.

The package is layered as:
- ``core``: region-independent normalisation, context, claiming, strength,
  canonicalisation, redaction and result formatting;
- ``registry``: declarative recognizer specs and discovery;
- ``global``: identifiers not tied to a country;
- ``regions``: India, US, Singapore and individual EU country modules.
"""

# Importing the layer packages registers every built-in recognizer.
import importlib as _importlib

from .registry import (  # noqa: F401
    RecognizerSpec,
    recognizer_by_id,
    register_recognizer,
)
# ``global`` is a Python keyword, so the layer is imported dynamically.
_global = _importlib.import_module(__name__ + ".global")
_regions = _importlib.import_module(__name__ + ".regions")
from .core import (  # noqa: E402
    CONTEXT_WINDOW,
    NEGATIVE_CONTEXT_LOOKBEHIND,
    count_matches,
    detect,
    get_recognizers,
    known_countries,
    known_regions,
    normalize_digits,
    redact,
    select_recognizers,
)
from .core.normalization import (  # noqa: E402
    ascii_digits,
    collapse_whitespace,
    normalize_digits as _normalize_digits,
    strip_whitespace,
)
# ``global`` is a Python keyword, so the DOB helpers are imported dynamically.
_dob_module = _importlib.import_module(__name__ + ".global.dob")
configure_dob = _dob_module.configure_dob
dob_config = _dob_module.dob_config
dob_date_valid = _dob_module.dob_date_valid
parse_date_of_birth = _dob_module.parse_date_of_birth
reset_dob_config = _dob_module.reset_dob_config


def all_recognizers():
    """Return metadata for every registered recognizer."""
    return get_recognizers()


def get_recognizer(recognizer_id):
    """Return metadata for one registered recognizer id or alias."""
    from .registry.registry import all_recognizers as _all

    for spec in _all():
        if spec.id == recognizer_id or recognizer_id in getattr(spec, "aliases", ()):
            meta = spec.metadata()
            meta["priority"] = spec.priority
            return meta
    raise KeyError(f"unknown identifier class: {recognizer_id}")


def canonicalize(class_id, raw):
    """Canonical form for a raw value under the named recognizer class."""
    from .registry.registry import recognizer_by_id as _by_id

    try:
        spec = _by_id(class_id)
    except KeyError:
        from .registry.registry import all_recognizers as _all

        spec = next(
            (item for item in _all() if class_id in getattr(item, "aliases", ())),
            None,
        )
        if spec is None:
            raise KeyError(f"unknown identifier class: {class_id}") from None
    return spec.canonical(raw)


__all__ = [
    "CONTEXT_WINDOW",
    "NEGATIVE_CONTEXT_LOOKBEHIND",
    "RecognizerSpec",
    "all_recognizers",
    "ascii_digits",
    "canonicalize",
    "collapse_whitespace",
    "configure_dob",
    "count_matches",
    "detect",
    "dob_config",
    "dob_date_valid",
    "get_recognizer",
    "get_recognizers",
    "known_countries",
    "known_regions",
    "normalize_digits",
    "parse_date_of_birth",
    "redact",
    "register_recognizer",
    "reset_dob_config",
    "select_recognizers",
    "strip_whitespace",
]
