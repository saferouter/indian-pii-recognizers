"""Region-independent detection engine.

The core owns normalisation, orchestration, overlap claiming, context
validation, strength classification, canonicalisation, redaction and result
formatting. Country-specific rules and metadata are supplied entirely by
registered recognizer declarations.
"""

import bisect

from .context import (
    CONTEXT_WINDOW,
    NEGATIVE_CONTEXT_LOOKBEHIND,
    has_keyword_match,
)
from .normalization import normalize_digits
from ..registry.registry import call_hook


class Match(dict):
    """Match result mapping.

    The mapping keys are the documented result contract
    (``class``, ``entity_type``, ``category``, ``region``, ``countries``,
    ``start``, ``end``, ``text``, ``strength``, ``validated``, ``canonical``
    and ``placeholder``). There are no attribute aliases: access the fields
    as dictionary keys.
    """

    __slots__ = ()


def _overlaps(starts, ends, start, end):
    i = bisect.bisect_right(starts, start) - 1
    if i >= 0 and ends[i] > start:
        return True
    return i + 1 < len(starts) and starts[i + 1] < end


def _merge_spans(a_starts, a_ends, b_starts, b_ends):
    starts, ends = [], []
    i = j = 0
    while i < len(a_starts) and j < len(b_starts):
        if a_starts[i] <= b_starts[j]:
            starts.append(a_starts[i])
            ends.append(a_ends[i])
            i += 1
        else:
            starts.append(b_starts[j])
            ends.append(b_ends[j])
            j += 1
    starts.extend(a_starts[i:])
    ends.extend(a_ends[i:])
    starts.extend(b_starts[j:])
    ends.extend(b_ends[j:])
    return starts, ends


def _validate_text_and_registry():
    from ..registry.registry import all_recognizers

    return all_recognizers()


def known_regions():
    return ("GLOBAL", "IN", "US", "SG", "EU")


def known_countries(recognizers=None):
    if recognizers is None:
        recognizers = _validate_text_and_registry()
    countries = set()
    for spec in recognizers:
        if spec.region != "GLOBAL":
            countries.update(spec.countries)
    return tuple(sorted(countries))


_OPTION_KEYS = frozenset(
    ("regions", "countries", "classes", "include_global", "includeGlobal",
     "recognizer_options")
)


def _resolve_options(
    options,
    regions,
    countries,
    classes,
    include_global,
    recognizer_options,
):
    """Accept both keyword filters and a unified ``options`` mapping."""
    if options is not None:
        if not isinstance(options, dict):
            raise TypeError(
                "options must be a mapping of option names to values, "
                f"got {type(options).__name__}"
            )
        unknown = set(options) - _OPTION_KEYS
        if unknown:
            raise ValueError("unknown option(s): " + ", ".join(sorted(unknown)))
        if "includeGlobal" in options:
            if "include_global" in options:
                raise TypeError("use include_global, not both includeGlobal and include_global")
            include_global = options["includeGlobal"]
        if "regions" in options:
            if regions is not None:
                raise TypeError("regions provided twice")
            regions = options["regions"]
        if "countries" in options:
            if countries is not None:
                raise TypeError("countries provided twice")
            countries = options["countries"]
        if "classes" in options:
            if classes is not None:
                raise TypeError("classes provided twice")
            classes = options["classes"]
        if "include_global" in options:
            if include_global is not True:
                raise TypeError("include_global provided twice")
            include_global = options["include_global"]
        if "recognizer_options" in options:
            if recognizer_options is not None:
                raise TypeError("recognizer_options provided twice")
            recognizer_options = options["recognizer_options"]
    return regions, countries, classes, include_global, recognizer_options


def _resolve_recognizer_options(mapping):
    """Validate per-call recognizer options and normalise keys to ids.

    Keys may be recognizer ids or aliases (e.g. ``"date_of_birth"``); values
    must be plain option mappings that the recognizer's hooks merge over their
    module-wide configuration for the duration of the call.
    """
    if mapping is None:
        return None
    if not isinstance(mapping, dict):
        raise TypeError(
            "recognizer_options: must be a mapping of recognizer id to options"
        )
    from ..registry.registry import all_recognizers

    recognizers = all_recognizers()
    known_ids = {spec.id for spec in recognizers}
    aliases = {}
    for spec in recognizers:
        for alias in getattr(spec, "aliases", ()):
            aliases[alias] = spec.id
    resolved = {}
    for key, value in mapping.items():
        if not isinstance(value, dict):
            raise TypeError(f"recognizer_options[{key}]: must be a mapping")
        recognizer_id = aliases.get(key, key)
        if recognizer_id not in known_ids:
            raise ValueError(f"unknown recognizer for recognizer_options: {key}")
        resolved[recognizer_id] = value
    return resolved


def select_recognizers(
    regions=None,
    countries=None,
    classes=None,
    include_global=True,
):
    """Resolve the recognizers eligible under the supplied filters.

    Semantics:
    - No ``regions``/``countries`` filter selects every registered region.
    - ``regions`` selects top-level regions (``IN``, ``US``, ``SG``, ``EU``).
      ``EU`` enables every EU country module.
    - ``countries`` selects ISO country modules (``DE``, ``FR``, ...), and
      may also name IN/US/SG.
    - Global recognizers stay eligible regardless of regional/country
      selection unless ``include_global=False``.
    - Explicitly empty region/country/class selections select nothing from
      that dimension (they never silently mean "all").
    - ``classes`` intersects with the region/country scope.
    """
    recognizers = _validate_text_and_registry()
    known_ids = {spec.id for spec in recognizers}
    valid_regions = known_regions()
    valid_countries = set(known_countries(recognizers))

    if regions is not None:
        if isinstance(regions, str):
            regions = [regions]
        regions = list(regions)
        for region in regions:
            if region not in valid_regions:
                raise ValueError(f"unknown region: {region}")
        regions = set(regions)

    if countries is not None:
        if isinstance(countries, str):
            countries = [countries]
        countries = list(countries)
        for country in countries:
            if country not in valid_countries:
                raise ValueError(f"unknown country: {country}")
        countries = set(countries)

    aliases = {}
    for spec in recognizers:
        for alias in getattr(spec, "aliases", ()):
            aliases[alias] = spec.id

    class_filter = None
    if classes is not None:
        if isinstance(classes, str):
            class_names = [classes]
        else:
            try:
                class_names = list(classes)
            except TypeError:
                raise TypeError("classes: must be an iterable of class names") from None
        resolved = []
        for name in class_names:
            target = aliases.get(name, name)
            if target not in known_ids:
                raise ValueError(f"unknown identifier class(es): {name}")
            resolved.append(target)
        class_filter = set(resolved)

    scope_requested = regions is not None or countries is not None
    selected = []
    for spec in recognizers:
        if class_filter is not None and spec.id not in class_filter:
            continue
        if spec.region == "GLOBAL":
            if include_global:
                selected.append(spec)
            continue
        if not scope_requested:
            selected.append(spec)
            continue
        region_match = regions is not None and spec.region in regions
        country_match = countries is not None and bool(
            countries.intersection(spec.countries)
        )
        if region_match or country_match:
            selected.append(spec)
    return selected


def _default_strength(spec, raw, window):
    if spec.checksum_validated:
        return "strong"
    if spec.context_keywords:
        return (
            "strong"
            if has_keyword_match(spec.context_keywords, window)
            else "weak"
        )
    return "strong"


def _narrowed_span(narrowed, match_start, match_end, recognizer_id):
    """Validate the span returned by a recognizer's ``narrow_fn`` hook.

    The offsets must be integers describing a non-empty span contained
    within the regex match it refines, so a future recognizer hook cannot
    accidentally claim or redact unrelated text.
    """
    if not isinstance(narrowed, dict) or "start" not in narrowed or "end" not in narrowed:
        raise TypeError(
            f"recognizer {recognizer_id}: narrow_fn must return "
            '{"start": int, "end": int}'
        )
    start = narrowed["start"]
    end = narrowed["end"]
    if (
        not isinstance(start, int)
        or isinstance(start, bool)
        or not isinstance(end, int)
        or isinstance(end, bool)
        or start < match_start
        or end > match_end
        or start >= end
    ):
        raise TypeError(
            f"recognizer {recognizer_id}: narrow_fn returned invalid offsets "
            f"({start!r}, {end!r}); expected integers within the matched "
            f"span [{match_start}, {match_end})"
        )
    return start, end


def _is_disqualified(spec, raw, window, preceding, match, options):
    if spec.disqualified_if is not None:
        if call_hook(
            spec.disqualified_if, raw, window, preceding, spec.id, match, options
        ):
            return True
    if spec.negative_context:
        if has_keyword_match(spec.context_keywords, window):
            pass
        elif spec.negative_exempt is not None and spec.negative_exempt(raw):
            pass
        elif has_keyword_match(spec.negative_context, preceding):
            return True
    if spec.documentation_context and spec.documentation_predicate is not None:
        if spec.documentation_predicate(raw) and has_keyword_match(
            spec.documentation_context, window
        ):
            return True
    return False


def detect(
    text,
    options=None,
    *,
    regions=None,
    countries=None,
    classes=None,
    include_global=True,
    recognizer_options=None,
):
    """Return all accepted identifier matches in ``text``.

    ``options`` must be a mapping ``{"regions": ..., "countries": ...,
    "classes": ..., "include_global": ..., "recognizer_options": ...}``
    (matching the JavaScript API). Keyword-only shortcuts
    (``regions=``, ``countries=``, ``classes=``, ...) are also accepted.

    ``recognizer_options`` maps recognizer ids (or aliases) to per-call
    configuration, e.g. ``{"dob": {"day_first": True}}``; it overrides the
    recognizer's module-wide configuration for this call only and never
    mutates it.
    """
    regions, countries, classes, include_global, recognizer_options = _resolve_options(
        options, regions, countries, classes, include_global, recognizer_options
    )
    recognizer_options = _resolve_recognizer_options(recognizer_options)
    if not isinstance(text, str) or not text:
        return []
    selected = select_recognizers(
        regions=regions,
        countries=countries,
        classes=classes,
        include_global=include_global,
    )
    if not selected:
        return []
    text = normalize_digits(text)
    has_at = "@" in text
    merged_starts = []
    merged_ends = []
    pass_starts = []
    pass_ends = []
    found = []

    for spec in selected:
        if not has_at and spec.requires_at:
            continue
        # Resolve the recognizer's per-call configuration once, before any
        # match is inspected, so every hook of this call sees the same
        # snapshot even if module-wide configuration changes concurrently.
        call_options = recognizer_options.get(spec.id) if recognizer_options else None
        if spec.prepare_call is not None:
            call_options = call_hook(spec.prepare_call, call_options)
        pass_starts.clear()
        pass_ends.clear()
        for match in spec.regex.finditer(text):
            start, end = match.span()
            raw = match.group()
            if not raw:
                continue
            if spec.narrow_fn is not None:
                # The recognizer may narrow the regex match to the
                # identifier actually inside it (or reject it); the narrowed
                # span participates in claiming, validation and the result.
                narrowed = call_hook(
                    spec.narrow_fn,
                    raw,
                    {"start": start, "end": end, "text": text},
                    call_options,
                )
                if not narrowed:
                    continue
                start, end = _narrowed_span(narrowed, start, end, spec.id)
                raw = text[start:end]
            if _overlaps(merged_starts, merged_ends, start, end) or _overlaps(
                pass_starts, pass_ends, start, end
            ):
                continue
            if not spec.validate(raw, call_options):
                continue
            window_start = max(0, start - CONTEXT_WINDOW)
            window_end = min(len(text), end + CONTEXT_WINDOW)
            window = text[window_start:window_end]
            match_context = {
                "start": start,
                "end": end,
                "window_start": window_start,
                "window_end": window_end,
                "text": raw,
            }
            if spec.context_required and not has_keyword_match(
                spec.context_keywords, window
            ):
                continue
            preceding = text[max(0, start - NEGATIVE_CONTEXT_LOOKBEHIND) : start]
            if _is_disqualified(spec, raw, window, preceding, match_context, call_options):
                continue
            pass_starts.append(start)
            pass_ends.append(end)
            if spec.strength_fn is not None:
                strength = call_hook(
                    spec.strength_fn, raw, window, match_context, call_options
                )
            else:
                strength = _default_strength(spec, raw, window)
            canonical = spec.canonical(raw, call_options)
            item = {
                "class": spec.id,
                "entity_type": spec.entity_type,
                "category": spec.category,
                "region": spec.region,
                "countries": list(spec.countries),
                "start": start,
                "end": end,
                "text": raw,
                "strength": strength,
                "validated": bool(spec.checksum_validated or spec.reports_validated),
                "canonical": canonical,
                "placeholder": spec.placeholder,
            }
            if spec.result_extras is not None:
                item.update(call_hook(spec.result_extras, raw, call_options))
            found.append(item)
        if pass_starts:
            merged_starts, merged_ends = _merge_spans(
                merged_starts, merged_ends, pass_starts, pass_ends
            )
    found.sort(key=lambda item: (item["start"], item["end"]))
    return [Match(item) for item in found]


def redact(
    text,
    placeholder=None,
    *,
    options=None,
    regions=None,
    countries=None,
    classes=None,
    include_global=True,
    recognizer_options=None,
):
    """Replace accepted identifiers with placeholders.

    ``placeholder`` may be a fixed string, a mapping of class id to
    replacement, or omitted. A mapping containing only option keys is treated
    as the unified ``options`` mapping.
    """
    if isinstance(placeholder, dict) and placeholder and set(placeholder) <= _OPTION_KEYS:
        if options is not None:
            raise TypeError("options provided twice")
        options = placeholder
        placeholder = None
    if not text:
        return text
    found = detect(
        text,
        options,
        regions=regions,
        countries=countries,
        classes=classes,
        include_global=include_global,
        recognizer_options=recognizer_options,
    )
    out = []
    last = 0
    for item in found:
        out.append(text[last : item["start"]])
        if isinstance(placeholder, dict):
            out.append(placeholder.get(item["class"], "<masked>"))
        elif placeholder:
            out.append(placeholder)
        else:
            out.append(item["placeholder"])
        last = item["end"]
    out.append(text[last:])
    return "".join(out)


def count_matches(
    text,
    options=None,
    *,
    regions=None,
    countries=None,
    classes=None,
    include_global=True,
    recognizer_options=None,
):
    """Per-class counts and totals for the selected recognizers."""
    found = detect(
        text,
        options,
        regions=regions,
        countries=countries,
        classes=classes,
        include_global=include_global,
        recognizer_options=recognizer_options,
    )
    counts = {}
    strong_counts = {}
    for item in found:
        cls = item["class"]
        counts[cls] = counts.get(cls, 0) + 1
        if item["strength"] == "strong":
            strong_counts[cls] = strong_counts.get(cls, 0) + 1
    return {
        "counts": counts,
        "total": len(found),
        "strong_counts": strong_counts,
        "strong_total": sum(strong_counts.values()),
    }


def get_recognizers(
    options=None,
    *,
    regions=None,
    countries=None,
    classes=None,
    include_global=True,
    recognizer_options=None,
):
    """Metadata for every enabled recognizer under the given filters."""
    regions, countries, classes, include_global, _ = _resolve_options(
        options, regions, countries, classes, include_global, recognizer_options
    )
    result = []
    for spec in select_recognizers(
        regions=regions,
        countries=countries,
        classes=classes,
        include_global=include_global,
    ):
        meta = spec.metadata()
        meta["priority"] = spec.priority
        result.append(meta)
    return result
