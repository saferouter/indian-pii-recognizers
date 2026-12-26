"""Global date-of-birth recognizer.

DOB is not country-specific, but date ordering, separators and labels are.
This recognizer therefore:

- matches the supported date shapes and validates them as real calendar
  dates (month lengths and leap years) without assuming DD/MM or MM/DD;
- requires DOB context (``DOB``, ``Date of Birth``, ``Born``, ``जन्म तिथि``,
  ...) so a bare valid date is never reported as a date of birth;
- keeps genuinely ambiguous dates (e.g. ``04/05/1990``) un-canonicalised:
  the original text is preserved and ``date_ambiguous`` is reported instead
  of inventing a canonical value;
- lets callers pin a day-first/month-first reading and add documented age
  plausibility bounds through :func:`configure_dob` (module-wide defaults) or
  per call via ``detect(text, {"recognizer_options": {"dob": {...}}})``
  instead of silently imposing one global convention.

Date-specific result metadata (added by the engine via ``result_extras``):

``original``
    the matched (digit-normalised) source text
``date_format``
    the recognised format label, e.g. ``"DD/MM/YYYY"``;
    ``"DD/MM/YYYY|MM/DD/YYYY"`` when the ordering is ambiguous
``date_ambiguous``
    ``True`` when day/month ordering cannot be resolved
"""

import datetime as _datetime
import re

from ..core.context import has_keyword_match
from ..core.normalization import collapse_whitespace
from ..registry import RecognizerSpec, register_recognizer

# Shared whitespace class (mirrors core/normalization.py / PARITY.md).
_WS_INNER = r" \t\n\r\f\v\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
_WS = "[" + _WS_INNER + "]"
# Numeric date separators plus the separators allowed around month names.
_DATE_SEP = "[" + _WS_INNER + r".\-]"
# Token boundary class for date tokens: digits plus the letters of every
# supported month-name script (Latin + Latin Extended + Devanagari).
_BOUNDARY = "0-9A-Za-z\u00c0-\u024f\u1e00-\u1eff\u0900-\u097f"

_MONTHS = {
    # English full and abbreviated names.
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
    "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
    "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
    # Hindi (Devanagari) month names.
    "जनवरी": 1, "फरवरी": 2, "फ़रवरी": 2, "मार्च": 3, "अप्रैल": 4, "मई": 5,
    "जून": 6, "जुलाई": 7, "अगस्त": 8, "सितंबर": 9, "सितम्बर": 9,
    "अक्टूबर": 10, "अक्तूबर": 10, "नवंबर": 11, "नवम्बर": 11,
    "दिसंबर": 12, "दिसम्बर": 12,
    # German.
    "januar": 1, "februar": 2, "märz": 3, "mai": 5, "juni": 6, "juli": 7,
    "oktober": 10, "dezember": 12, "mär": 3, "okt": 10, "dez": 12,
    # French.
    "janvier": 1, "février": 2, "avril": 4, "juin": 6, "juillet": 7,
    "mars": 3, "août": 8, "septembre": 9, "octobre": 10, "décembre": 12,
    "janv": 1, "févr": 2, "avr": 4, "juil": 7, "déc": 12,
    # Spanish.
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12, "ene": 1, "abr": 4,
    # Italian.
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5,
    "giugno": 6, "luglio": 7, "agosto": 8, "settembre": 9, "ottobre": 10,
    "novembre": 11, "dicembre": 12, "gen": 1,
    # Portuguese.
    "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5,
    "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10,
    "novembro": 11, "dezembro": 12,
    # Dutch.
    "januari": 1, "februari": 2, "maart": 3, "mei": 5, "augustus": 8,
    "mrt": 3,
    # Polish (genitive forms used in dates, plus common abbreviations).
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5,
    "czerwca": 6, "lipca": 7, "sierpnia": 8, "września": 9,
    "października": 10, "listopada": 11, "grudnia": 12,
    "sty": 1, "lut": 2, "kwi": 4, "cze": 6, "sie": 8, "wrz": 9, "paź": 10,
    "lis": 11, "gru": 12,
}

# Month-name tokens that are abbreviated despite being longer than three
# characters (or whose full form is another language's abbreviation).
_EXTRA_ABBREVIATIONS = frozenset(
    ("sept", "janv", "févr", "avr", "juil", "déc"),
)

_MONTH_ALT = "|".join(
    re.escape(name)
    for name in sorted(_MONTHS, key=lambda name: (-len(name), name))
)

_NUMERIC_SOURCE = (
    r"[0-9]{4}([./\-])[0-9]{1,2}\1[0-9]{1,2}"
    r"|[0-9]{1,2}([./\-])[0-9]{1,2}\2[0-9]{4}"
)
_DAY_FIRST_SOURCE = (
    r"[0-9]{1,2}" + _DATE_SEP + "+" + "(" + _MONTH_ALT + ")"
    r"(?:" + _DATE_SEP + r"+|," + _WS + r"?)[0-9]{4}"
)
_MONTH_FIRST_SOURCE = (
    "(" + _MONTH_ALT + r")\.?" + _WS + r"[0-9]{1,2},?" + _WS + r"[0-9]{4}"
)
_DOB_RE = re.compile(
    "(?<![" + _BOUNDARY + "])"
    "(?:" + _NUMERIC_SOURCE + "|" + _DAY_FIRST_SOURCE + "|"
    + _MONTH_FIRST_SOURCE + ")"
    "(?![" + _BOUNDARY + "])",
    re.IGNORECASE,
)

_NUMERIC_YEAR_FIRST_RE = re.compile(
    r"^([0-9]{4})([./\-])([0-9]{1,2})\2([0-9]{1,2})$"
)
_NUMERIC_DAY_MONTH_RE = re.compile(
    r"^([0-9]{1,2})([./\-])([0-9]{1,2})\2([0-9]{4})$"
)


# --- configuration ----------------------------------------------------------

DEFAULT_CONFIG = {
    # None = resolve day/month ordering by context and ambiguity rules only;
    # True = prefer day-first (DD/MM), False = prefer month-first (MM/DD).
    "day_first": None,
    # A date of birth cannot lie in the future; set True to allow one.
    "allow_future": False,
    # Optional age plausibility bounds in years (None = disabled).
    "min_age": None,
    "max_age": None,
    # Optional reference "today" as a datetime.date (deterministic tests).
    "now": None,
}

_CONFIG_KEYS = frozenset(DEFAULT_CONFIG)
# The shared default configuration. It is only ever *replaced* (a freshly
# constructed mapping bound to the module name), never mutated in place: a
# detection call that has already resolved its configuration keeps a stable
# reference while new calls see the replacement.
_CONFIG = dict(DEFAULT_CONFIG)


def _is_calendar_date(value):
    if not isinstance(value, _datetime.date):
        return False
    return value == _datetime.date(value.year, value.month, value.day)


def _sanitize_config(options):
    clean = {}
    if options is None:
        return clean
    if not isinstance(options, dict):
        raise TypeError("DOB configuration must be a mapping")
    for key, value in options.items():
        if key not in _CONFIG_KEYS:
            raise TypeError(f"unknown DOB configuration key: {key}")
        if key == "day_first":
            if value is not None and not isinstance(value, bool):
                raise TypeError("DOB day_first must be None, True or False")
        elif key == "allow_future":
            if not isinstance(value, bool):
                raise TypeError("DOB allow_future must be a boolean")
        elif key in ("min_age", "max_age"):
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                # bool is a subclass of int in Python; reject it explicitly so
                # min_age=True cannot slip through where JavaScript's typeof
                # check rejects booleans (API parity).
                raise TypeError(f"DOB {key} must be None or a non-negative integer")
        elif key == "now":
            if value is not None and not _is_calendar_date(value):
                raise TypeError("DOB now must be None or a datetime.date")
        clean[key] = value
    return clean


def configure_dob(options=None):
    """Update the module-wide DOB configuration (see ``DEFAULT_CONFIG``).

    Intended for application-wide defaults only — not tenant-specific or
    request-specific configuration. It sets the shared default that every
    ``detect()`` call starts from; a call can override it for itself via
    ``{"recognizer_options": {"dob": {...}}}``, which never mutates this
    state.

    The configuration is replaced atomically: a freshly constructed mapping
    is bound to the module name instead of mutating the previous one in
    place, so detection calls that already hold a reference (or a resolved
    snapshot) keep a consistent view while new calls see the replacement.
    """
    global _CONFIG
    clean = _sanitize_config(options)
    _CONFIG = {**DEFAULT_CONFIG, **clean}
    return dict(_CONFIG)


def reset_dob_config():
    """Restore the default DOB configuration (atomic replacement)."""
    global _CONFIG
    _CONFIG = dict(DEFAULT_CONFIG)
    return dict(_CONFIG)


def dob_config():
    """Return a copy of the current (module-wide default) DOB configuration."""
    return dict(_CONFIG)


def _resolve_config(options):
    if options is None:
        return _CONFIG
    merged = dict(_CONFIG)
    merged.update(_sanitize_config(options))
    return merged


# Configuration precedence for every DOB hook: per-call options (passed by the
# engine from ``detect(text, {"recognizer_options": {"dob": {...}}})``)
# override the module-wide configuration set through :func:`configure_dob`,
# which overrides :data:`DEFAULT_CONFIG`. Module state is therefore only a
# shared default; separate ``detect()`` calls can use different date-order and
# plausibility rules without affecting one another.


def _prepare_call_options(options=None):
    """Resolve the effective DOB configuration once per detection call.

    The engine invokes this before inspecting any candidate and passes the
    returned snapshot to every DOB hook of the call, so a concurrent
    :func:`configure_dob` can never make hooks inherit different shared
    defaults mid-call. The snapshot is complete (it always contains every
    ``DEFAULT_CONFIG`` key, with per-call options applied over the
    module-wide configuration) and detached: it is a fresh mapping, never
    the live module configuration object.
    """
    return dict(_resolve_config(options))


# --- calendar helpers -------------------------------------------------------

def _is_leap_year(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_month(year, month):
    if month == 2:
        return 29 if _is_leap_year(year) else 28
    return (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[month - 1]


def _calendar_valid(year, month, day):
    if not isinstance(year, int) or year < 1 or year > 9999:
        return False
    if not isinstance(month, int) or month < 1 or month > 12:
        return False
    if not isinstance(day, int) or day < 1:
        return False
    return day <= _days_in_month(year, month)


def _default_now():
    return _datetime.datetime.now(_datetime.timezone.utc).date()


def _resolve_now(config):
    return config["now"] or _default_now()


def _full_years_at(date, now):
    age = now.year - date["year"]
    if (now.month, now.day) < (date["month"], date["day"]):
        age -= 1
    return age


def _is_future(date, now):
    return (date["year"], date["month"], date["day"]) > (
        now.year,
        now.month,
        now.day,
    )


# --- parsing ----------------------------------------------------------------

def _month_from_token(token):
    if not token:
        return None
    return _MONTHS.get(token.lower())


def _is_abbrev_token(token):
    return len(token) <= 3 or token in _EXTRA_ABBREVIATIONS


def _resolve_numeric(year, first, second, sep, year_first, config):
    if year_first:
        # ISO-style year-first reading is preferred; the swapped reading only
        # applies when the month slot is not a valid month.
        candidates = (
            {"day": second, "month": first, "format": f"YYYY{sep}MM{sep}DD"},
            {"day": first, "month": second, "format": f"YYYY{sep}DD{sep}MM"},
        )
    elif config["day_first"] is False:
        candidates = (
            {"day": second, "month": first, "format": f"MM{sep}DD{sep}YYYY"},
            {"day": first, "month": second, "format": f"DD{sep}MM{sep}YYYY"},
        )
    else:
        candidates = (
            {"day": first, "month": second, "format": f"DD{sep}MM{sep}YYYY"},
            {"day": second, "month": first, "format": f"MM{sep}DD{sep}YYYY"},
        )
    if (
        config["day_first"] is None
        and not year_first
        and 1 <= first <= 12
        and 1 <= second <= 12
        and first != second
    ):
        return {
            "year": year,
            "first": first,
            "second": second,
            "day": None,
            "month": None,
            "ambiguous": True,
            "format": f"DD{sep}MM{sep}YYYY|MM{sep}DD{sep}YYYY",
        }
    for candidate in candidates:
        if _calendar_valid(year, candidate["month"], candidate["day"]):
            result = {"year": year, "first": first, "second": second}
            result.update(candidate)
            result["ambiguous"] = False
            return result
    return None


def parse_date_of_birth(raw, options=None):
    """Parse a date-of-birth candidate into its components.

    Returns ``None`` for unparseable text, and a mapping with ``year``,
    ``day``, ``month``, ``ambiguous`` and ``format`` otherwise. For ambiguous
    dates ``day``/``month`` stay ``None``: the caller decides whether a
    canonical value may be manufactured (it is not, by default).
    """
    config = _resolve_config(options)
    s = collapse_whitespace(str(raw)) if raw is not None else ""
    if not s:
        return None
    m = _NUMERIC_YEAR_FIRST_RE.match(s)
    if m:
        resolved = _resolve_numeric(
            int(m.group(1)), int(m.group(3)), int(m.group(4)),
            m.group(2), True, config,
        )
        if resolved is None:
            return None
        resolved["year_first"] = True
        return resolved
    m = _NUMERIC_DAY_MONTH_RE.match(s)
    if m:
        resolved = _resolve_numeric(
            int(m.group(4)), int(m.group(1)), int(m.group(3)),
            m.group(2), False, config,
        )
        if resolved is None:
            return None
        resolved["year_first"] = False
        return resolved
    spaced = collapse_whitespace(re.sub(r"[.,\-]+", " ", s))
    parts = spaced.split(" ")
    if len(parts) != 3:
        return None
    if re.fullmatch(r"[0-9]{1,2}", parts[0]) and re.fullmatch(r"[0-9]{4}", parts[2]):
        month = _month_from_token(parts[1])
        if month is None:
            return None
        return {
            "year": int(parts[2]),
            "day": int(parts[0]),
            "month": month,
            "ambiguous": False,
            "year_first": False,
            "format": _day_month_name_format(s.lower(), parts[1].lower()),
        }
    if re.fullmatch(r"[0-9]{1,2}", parts[1]) and re.fullmatch(r"[0-9]{4}", parts[2]):
        month = _month_from_token(parts[0])
        if month is None:
            return None
        return {
            "year": int(parts[2]),
            "day": int(parts[1]),
            "month": month,
            "ambiguous": False,
            "year_first": False,
            "format": _month_day_name_format(s.lower(), parts[0].lower()),
        }
    return None


def _day_month_name_format(lower_raw, token):
    abbrev = _is_abbrev_token(token)
    if f"-{token}" in lower_raw or f"{token}-" in lower_raw:
        return "DD-MMM-YYYY" if abbrev else "DD-Month-YYYY"
    return "DD MMM YYYY" if abbrev else "DD Month YYYY"


def _month_day_name_format(lower_raw, token):
    abbrev = _is_abbrev_token(token)
    if re.search(r"[0-9]{1,2}\s*,", lower_raw):
        return "MMM DD, YYYY" if abbrev else "Month DD, YYYY"
    return "MMM DD YYYY" if abbrev else "Month DD YYYY"


# --- validation and canonicalisation ----------------------------------------

def dob_date_valid(raw, options=None):
    """Calendar validity plus the configured plausibility rules.

    Ambiguous dates are accepted when at least one reading is plausible; they
    still carry no canonical value.
    """
    config = _resolve_config(options)
    interp = parse_date_of_birth(raw, options)
    if interp is None:
        return False
    now = _resolve_now(config)
    if interp["ambiguous"]:
        candidates = (
            (interp["first"], interp["second"]),
            (interp["second"], interp["first"]),
        )
    else:
        candidates = ((interp["day"], interp["month"]),)
    for day, month in candidates:
        if not _calendar_valid(interp["year"], month, day):
            continue
        date = {"year": interp["year"], "month": month, "day": day}
        if not config["allow_future"] and _is_future(date, now):
            continue
        if config["min_age"] is not None or config["max_age"] is not None:
            age = _full_years_at(date, now)
            if config["min_age"] is not None and age < config["min_age"]:
                continue
            if config["max_age"] is not None and age > config["max_age"]:
                continue
        return True
    return False


def canonical_date_of_birth(raw, options=None):
    """Canonical ISO-8601 form, or ``None`` for ambiguous dates.

    Ambiguity is reported explicitly (``date_ambiguous``) instead of
    manufacturing a canonical date.
    """
    interp = parse_date_of_birth(raw, options)
    if (
        interp is None
        or interp["ambiguous"]
        or interp["day"] is None
        or interp["month"] is None
    ):
        return None
    return "{:04d}-{:02d}-{:02d}".format(
        interp["year"], interp["month"], interp["day"]
    )


def dob_extras(raw, options=None):
    """Date-specific metadata merged into every DOB match."""
    interp = parse_date_of_birth(raw, options)
    return {
        "original": str(raw),
        "date_format": interp["format"] if interp else None,
        "date_ambiguous": interp["ambiguous"] if interp else False,
    }


# --- context ----------------------------------------------------------------

_STRONG_LABELS = (
    "dob", "d.o.b", "date of birth", "birth date", "birthdate",
    "जन्म तिथि", "जन्म तारीख", "जन्म दिनांक",
    "janm tithi", "janm tarikh", "janm dinank",
    "geburtsdatum", "date de naissance", "fecha de nacimiento",
    "data di nascita", "geboortedatum", "data de nascimento",
    "data urodzenia", "syntymäaika", "födelsedatum", "fødselsdato",
)
_GENERIC_LABELS = (
    "born", "birth", "geboren", "nacimiento", "nascita", "nascimento",
    "janm", "जन्म",
)
_CONTEXT_KEYWORDS = _STRONG_LABELS + _GENERIC_LABELS

_NEGATIVE_LABELS = (
    "invoice", "invoice date", "bill date", "statement date",
    "transaction", "transaction date", "txn",
    "booking", "booking date", "reservation", "reservation date",
    "expiry", "expiry date", "expires", "expires on", "expiration",
    "expiration date", "valid until", "valid thru", "valid through",
    "valid till", "valid upto", "valid up to", "valid from",
    "issue date", "date of issue", "issued on", "issued",
    "appointment", "appointment date", "employment", "joining",
    "joining date", "date of joining", "start date", "end date",
    "order date", "purchase date", "purchased on", "delivery date",
    "dispatch date", "shipment date", "due date", "payment due",
)

# Context keywords are matched with the shared boundary rules; the proximity
# check below needs positions, so the label patterns are compiled locally.
# Each label carries its classification: strong/explicit, weak/generic, or
# negative (transactional). Positive labels are scanned before negative ones
# so exact-gap ties keep the positive reading (previous behaviour).
_LABEL_BOUNDARY = "A-Za-z0-9_\u0900-\u0D7F"


def _label_pattern(word):
    body = (_WS + "+").join(re.escape(part) for part in word.split(" "))
    return (
        "(?<![" + _LABEL_BOUNDARY + "])" + body
        + "(?![" + _LABEL_BOUNDARY + "])"
    )


def _label_entry(word, strong=False, negative=False):
    return {
        "keyword": word,
        "pattern": re.compile(_label_pattern(word), re.IGNORECASE),
        "strong": strong,
        "negative": negative,
    }


_CONTEXT_ENTRIES = tuple(
    [_label_entry(word, strong=True) for word in _STRONG_LABELS]
    + [_label_entry(word) for word in _GENERIC_LABELS]
)
_NEGATIVE_ENTRIES = tuple(
    _label_entry(word, negative=True) for word in _NEGATIVE_LABELS
)
_ALL_ENTRIES = _CONTEXT_ENTRIES + _NEGATIVE_ENTRIES


def _nearest_label(window, match_start, match_end, preceding, entries=_ALL_ENTRIES):
    """Nearest label to a candidate span inside ``window``, or ``None``.

    ``preceding`` selects labels that end before the span (gap = span start -
    label end); otherwise labels that start after it (gap = label start - span
    end). Labels overlapping the span are ignored. Exact ties keep the earlier
    entry (strong before generic before negative).
    """
    best = None
    for entry in entries:
        for match in entry["pattern"].finditer(window):
            keyword_start, keyword_end = match.span()
            if preceding:
                if keyword_end > match_start:
                    continue
                gap = match_start - keyword_end
            else:
                if keyword_start < match_end:
                    continue
                gap = keyword_start - match_end
            if best is None or gap < best["gap"]:
                best = {
                    "gap": gap,
                    "keyword": entry["keyword"],
                    "strong": entry["strong"],
                    "negative": entry["negative"],
                }
    return best


def dob_disqualified(raw, window, preceding=None, recognizer_id=None, match=None, options=None):
    """Disqualify dates whose naming label is transactional.

    The label that immediately precedes a date is the one that names it, so
    the match is disqualified when the nearest preceding label is
    transactional (invoice, expiry, issue date, ...). When no label precedes
    the date, the nearest following label decides instead. The engine's
    context-required gate has already confirmed a DOB label exists in the
    window (e.g. ``DOB: 25/12/1990. Expiry date: 04/05/1990``).

    The candidate position comes from the engine-supplied match context
    (``start``/``end`` in the normalised text, ``window_start`` the origin of
    the window slice); it is never reconstructed by searching for the matched
    text, so repeated identical dates inside one window are each associated
    with their own label.
    """
    if not window:
        return False
    if not has_keyword_match(_CONTEXT_KEYWORDS, window):
        return False
    if not match:
        return False
    start = match["start"] - match["window_start"]
    end = start + (match["end"] - match["start"])
    if start < 0 or end > len(window):
        return False
    nearest = _nearest_label(window, start, end, True)
    if nearest is not None:
        return bool(nearest["negative"])
    nearest = _nearest_label(window, start, end, False)
    return bool(nearest["negative"]) if nearest is not None else False


def _dob_strength(raw, window, match=None, options=None):
    """Strength follows the label associated with *this* date candidate.

    The nearest preceding label — or, failing that, the nearest following one
    — decides: explicit labels (``DOB``, ``D.O.B.``, ``Date of birth``,
    ``Geburtsdatum``, ``जन्म तिथि``, ...) yield ``"strong"``; generic ones
    (``Born``, ``जन्म``, ...) yield ``"weak"``. Without match context (direct
    legacy calls) the classification falls back to any strong label in the
    window, matching the pre-position-aware behaviour.
    """
    fallback = "strong" if has_keyword_match(_STRONG_LABELS, window) else "weak"
    if not window:
        return "weak"
    if not match:
        return fallback
    start = match["start"] - match["window_start"]
    end = start + (match["end"] - match["start"])
    if start < 0 or end > len(window):
        return fallback
    label = _nearest_label(window, start, end, True, entries=_CONTEXT_ENTRIES)
    if label is None:
        label = _nearest_label(window, start, end, False, entries=_CONTEXT_ENTRIES)
    if label is None:
        return fallback
    return "strong" if label["strong"] else "weak"


register_recognizer(
    RecognizerSpec(
        id="dob",
        entity_type="DATE_OF_BIRTH",
        category="personal",
        region="GLOBAL",
        countries=(),
        sensitivity="high",
        description=(
            "Date of birth (context required; calendar-validated; ambiguous"
            " day/month ordering preserved)"
        ),
        regex=_DOB_RE,
        placeholder="<DATE_OF_BIRTH>",
        priority=40,
        context_required=True,
        context_keywords=_CONTEXT_KEYWORDS,
        validator=dob_date_valid,
        canonicalizer=canonical_date_of_birth,
        result_extras=dob_extras,
        reports_validated=True,
        disqualified_if=dob_disqualified,
        strength_fn=_dob_strength,
        prepare_call=_prepare_call_options,
        aliases=("date_of_birth",),
    )
)
