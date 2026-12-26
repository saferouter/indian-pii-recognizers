# Python / JavaScript parity contract

`saferouter-pii-recognizers` (Python) and `@saferouter/pii-recognizers`
(JavaScript, primary artifact) implement one detection contract on top of the
same country-independent core and the same 53 registered recognizers. This
document states the shared contract and the intentional runtime/interface
differences.

The shared data lives in two generated files:

- `shared/taxonomy.json` — schema version, region/category tables and metadata
  for every recognizer (id, entity type, category, region, countries,
  sensitivity, context/checksum flags, `requires_at`,
  `is_business_identifier`, aliases, placeholder, description, priority).
  Also embedded in `js/core/taxonomy-data.js` for the dependency-free browser
  build.
- `shared/vectors.json` — synthetic shared test vectors. Each vector records
  the input text, optional filter options, expected classes, strong classes,
  full ordered matches and default redaction output.

Regenerate them from the Python registry with `python3
scripts/build_taxonomy.py` and `python3 scripts/build_vectors.py` after changing
rules or metadata. The Python (`tests/test_shared_vectors.py`) and JavaScript
(`js/api.test.mjs`, `js/test.mjs`) suites execute the same vectors and assert
the full observable result.

## Shared contract

### Recognizers, priority and filter selection

The combined registry has 53 recognizers:

| Region | Count | Scope |
| --- | ---: | --- |
| `GLOBAL` | 5 | `email`, `credit_card`, `iban`, `dob`, `phone` |
| `IN` | 23 | preserved Indian recognizers (dates of birth are global now) |
| `US` | 8 | SSN, ITIN, EIN, passport, driver's licence, routing number, bank account, phone |
| `SG` | 6 | NRIC, FIN, UEN, phone, passport, bank account |
| `EU` | 11 | per-country modules for DE, FR, IT, ES (DNI + NIE), NL, PL, FI, PT, BE, SE |

There is no aggregate EU identifier recognizer; `regions: ["EU"]` selects all
country modules under the EU region.

Both languages resolve filters identically:

- No `regions` or `countries` filter makes all registered regional/country
  recognizers eligible (plus global recognizers unless excluded).
- `regions` accepts `GLOBAL`, `IN`, `US`, `SG`, `EU`; unknown values error.
- `countries` accepts the ISO codes that have modules (`IN`, `US`, `SG`,
  `BE`, `DE`, `ES`, `FI`, `FR`, `IT`, `NL`, `PL`, `PT`, `SE`); `EU` is not a
  country and errors.
- When both `regions` and `countries` are supplied, they are **unioned**.
- `classes` intersects the selected scope. A bare string is accepted as a
  one-element list; other iterables are accepted. Canonical IDs and aliases
  (such as `creditcard` → `credit_card`) resolve to canonical IDs. Unknown
  class names raise `ValueError` (Python) / `Error` (JavaScript); non-iterable
  values raise `TypeError`.
- `includeGlobal: false` / `include_global=False` excludes the five global
  recognizers independently of regional selection. Supplying both camelCase
  and snake_case spellings together is an error.
- Explicitly empty `regions: []`, `countries: []`, or `classes: []` selects
  nothing from that dimension. It never means "all". Globals remain eligible
  for empty `regions`/`countries` unless `includeGlobal` is false.
- Unknown option keys and duplicate keyword/mapping arguments error rather
  than being ignored.

The same selection applies to `detect`, `redact`, `countMatches` /
`count_matches`, `getRecognizers` / `get_recognizers`, and
`selectRecognizers` / `select_recognizers`.

Recognizers are tried in ascending `priority` order (ties by registration
order). Accepted matches claim their spans so no two returned matches overlap.
An unselected recognizer never claims or suppresses a selected one. With all
regions enabled, cross-region shapes are resolved by priority: for example US
`ssn` (330) claims a hyphenated 9-digit value before India `bank` (900), while
an India-only scope treats the same shape as a weak India `bank` candidate.
US/SG bank priorities are above India `bank` so an all-region scan behaves like
the legacy default for the overlapping cases. Use filters to get
deployment-specific behavior.

### Matching, normalization, offsets and strength

- Input is a string. Non-string or empty input yields no matches in both
  languages.
- Digits are normalised before matching using the shared digit map:
  Arabic-Indic (`0660`), Extended Arabic-Indic (`06F0`), Devanagari (`0966`),
  Bengali (`09E6`), Gurmukhi (`0A66`), Gujarati (`0AE6`), Oriya (`0B66`),
  Tamil (`0BE6`), Telugu (`0C66`), Kannada (`0CE6`), Malayalam (`0D66`) and
  fullwidth (`FF10`) decimal digits. No other Unicode decimal digits are
  normalised, and patterns treat only ASCII `0-9` as digits.
- `text` on an accepted match is the matched substring after digit
  normalisation. `start`/`end` are half-open offsets into the caller's
  original input and always address the original string: Python offsets count
  Unicode code points, JavaScript offsets count UTF-16 code units. For BMP
  input (including all supported Indic digit blocks) they agree; non-BMP
  characters before a match make numeric offsets differ while spans and
  semantics still agree. Shared vectors store Python code-point offsets and the
  JavaScript suite converts them for comparison.
- Whitespace is the ECMAScript `\s` set: `U+0009`–`U+000D`, `U+0020`,
  `U+00A0`, `U+1680`, `U+2000`–`U+200A`, `U+2028`, `U+2029`, `U+202F`,
  `U+205F`, `U+3000`, `U+FEFF`. In particular `U+001C`–`U+001F` and `U+0085`
  are not whitespace under this contract. Python uses this explicit set rather
  than Python's own `str.isspace()` definition.
- Word boundaries are ASCII `[A-Za-z0-9_]` (JavaScript `\b`). Cue/context
  folding is ASCII-only, equivalent to JavaScript `/i` on ASCII words; runtime
  Unicode case mappings are not part of detection rules.
- Context is searched in a ±40-character window (`CONTEXT_WINDOW = 40`).
  Negative-context labels are searched only in the 64 characters preceding a
  candidate (`NEGATIVE_CONTEXT_LOOKBEHIND = 64`).
- `@`-shaped recognizers skip scanning when the normalized input contains no
  `@` (`requires_at` in taxonomy).
- `validated` is `true` only for recognised classes with a deterministic
  checksum (`checksum_validated`), such as Aadhaar/Verhoeff, credit card/Luhn,
  GSTIN mod-36, IBAN mod-97 + country length, US routing number, NRIC/FIN/UEN
  and the listed EU checksum identifiers. Structural-only recognizers always
  report `false`; structural validity is not a claim that an identifier was
  issued.
- `strength` is `"strong"` or `"weak"`. Checksum-validated matches are strong.
  PAN is strong for a valid holder character or nearby `pan` context; IFSC is
  strong for an uppercase prefix or nearby banking context; other
  context-bearing recognizers are strong only with a nearby keyword; classes
  without context keywords are strong. Ambiguous shapes without context are
  weak.
- Context gating (`context_required`) and negative-context/documentation
  guards are applied identically. Explicit non-PII labels such as `order`,
  `tracking`, `reference`, `timestamp`, `sku`, `batch` disqualify shape-only
  candidates unless positive context is present (with the documented
  exceptions such as an uppercase IFSC prefix and checksum-failing
  Aadhaar/card shapes under their own labels). A PAN with an invalid holder
  character under documentation/example wording is rejected.

### Result contract and redaction

Every accepted match contains exactly these enumerable fields in both
languages:

```text
class, entity_type, category, region, countries, start, end, text,
strength, validated, canonical, placeholder
```

- `class`: canonical class ID.
- `entity_type`, `category`, `region`, `countries`: taxonomy metadata;
  `countries` is an ISO applicability list (`[]` for globals except IBAN's
  listed countries).
- `canonical`: comparable normalized value using the same per-class rules
  (digits only / compact for numeric identifiers, uppercase/separators removed
  for alphanumeric codes, lowercase email/UPI/ABHA addresses, country prefix
  handling for phones, whitespace-collapsed/lowercased heuristics, etc.).
- `placeholder`: default `<UPPER_SNAKE>` redaction label.

Counts have the same class keys and totals in both languages:

```json
{
  "counts": {"pan": 1},
  "total": 1,
  "strongCounts": {"pan": 1},
  "strongTotal": 1
}
```

Python returns `strong_counts` / `strong_total`; JavaScript returns
`strongCounts` / `strongTotal` and also includes snake_case copies
(`strong_counts`, `strong_total`) for parity. Tokens are aliases on input and
canonical IDs on output/count keys: a card count is `credit_card`, never
`creditcard`.

Redaction replaces every accepted match (weak and strong) with its class
placeholder by default, a fixed replacement string, or a per-class mapping
(missing keys become `<masked>`). A mapping argument containing only option
keys is treated as options. Falsy text is returned unchanged. The same filters
work for `redact(text, options)` in both languages.

### Error conventions

| Condition | Python | JavaScript |
| --- | --- | --- |
| Unknown region/country/class/option key | `ValueError` | `Error` |
| Non-iterable filter value | `TypeError` | `TypeError` |
| Duplicate option sources | `TypeError` | `Error` / `TypeError` |
| Invalid validator check-digit helper input | `ValueError` / `RangeError` equivalents | `RangeError` / `Error` |

Message wording is not part of the contract. Validators and canonicalisation
coerce inputs with Python `str()` versus JavaScript `String()`, so callers
should pass strings; values such as `None`/`null` stringify differently.

## Intentional differences

These are interface/runtime differences, not detection-rule differences.

### Language surface

| Area | Python (`saferouter_pii`) | JavaScript (`@saferouter/pii-recognizers`) |
| --- | --- | --- |
| Import | `import saferouter_pii as sp` | `import SR, { detect, redact, ... } from '@saferouter/pii-recognizers'` |
| Detection | `detect(text, options=None, *, regions=None, countries=None, classes=None, include_global=True, recognizer_options=None)` | `detect(text, options)` where the second argument may be an options object or a legacy class/classes value |
| Positional second argument | Mapping of options or legacy class name/iterable | Options object or legacy class name/iterable |
| Counts call | `count_matches(...)` | `countMatches(...)` |
| Redaction | `redact(text, placeholder=None, *, options=None, regions=None, ...)` | `redact(text, placeholder, options)` with options-aware second argument |
| Result object | `Match(dict)` with mapping keys and attribute aliases (`data_class`, `entity_type`, `type`, and any key through `__getattr__`) | Plain mutable object with contract fields plus non-enumerable `dataClass`/`entityType` getters |
| Counts object | snake_case keys only (`counts`, `total`, `strong_counts`, `strong_total`) | camelCase keys plus snake_case count aliases |
| DOB configuration | `configure_dob`, `dob_config`, `reset_dob_config`, `parse_date_of_birth`, `dob_date_valid`, per-call `recognizer_options` (`{"dob": {...}}`) | `configureDob`, `dobConfig`, `resetDobConfig`, `parseDateOfBirth`, `dobDateValid`, per-call `recognizerOptions` (`{ dob: {...} }`) (named exports and on `SR`) |
| Registry metadata | `get_recognizers()` returns list of metadata dicts; `get_recognizer(id)` returns one dict or raises `KeyError`; `RecognizerSpec` dataclasses are exposed in `saferouter_pii.registry` | `getRecognizers()`/`getRecognizer(id)` return metadata objects (throw `Error`); `RECOGNIZERS`, `recognizerById`, `registerRecognizer` are exported |
| Metadata aliases | `id`, `entity_type`, `category`, `context_required`, `checksum_validated`, `requires_at`, `is_business_identifier`, `aliases`, ... | Same taxonomy via `taxonomy.json`; legacy `SR.RECOGNIZERS` entries include camelCase and snake_case aliases and fresh regex clones per access |
| Browser/global namespace | None; import the package | Importing `js/index.js` also attaches the compatibility namespace to `globalThis.SR`; `js/pii-recognizers.global.js` is the committed classic IIFE build for `<script>`/`require` consumers |

Python exports helpers from submodules (`saferouter_pii.core`,
`saferouter_pii.global`, `saferouter_pii.regions`, validators in the country
modules) as well as the top-level API. JavaScript exports named validators,
normalization helpers, `TAXONOMY`, `IBAN_COUNTRIES`, validators and the `SR`
default namespace. Consult the module exports or `getRecognizers()` rather than
assuming legacy `indian_pii` or old `js/indian-pii.js` shapes.

### Runtime environment

- **Offsets:** Python code points versus JavaScript UTF-16 code units, as
  described above.
- **Case mapping:** `str.upper()`/`lower()` and `toUpperCase()`/`toLowerCase()`
  can differ for Unicode assignments newer than a runtime. Detection rules do
  not rely on runtime case mapping for non-ASCII cue characters; include a
  parity test if adding a rule that does.
- **Regex syntax:** implementations use language-native regex syntax but must
  implement the shared whitespace, digit, boundary and case rules. JavaScript
  scanner regexes are cloned per access so callers cannot mutate engine state.
- **No network/runtime dependencies:** Python uses only the standard library;
  JavaScript has no runtime dependencies and the classic bundle contains no
  network calls or dynamic module loading. Both are offline.
- **Optional Presidio:** Presidio remains an optional Python-only integration
  in the legacy `indian_pii` package (`indian_pii.presidio`). The new
  `saferouter_pii` package has no Presidio adapter; installing
  `saferouter-pii-recognizers[presidio]` alone does not change that.

## Legacy baseline and evaluation

The pre-refactor Python package `indian_pii/` and classic script
`js/indian-pii.js` are retained untouched for legacy tests, evaluation,
benchmark and downstream compatibility. They are not part of the new shared
contract:

- Legacy preserves its old class IDs (for example `creditcard`) and old
  APIs (`Identifier`, old JS `SR.detect(text, classes)` semantics, etc.).
- New India recognizers preserve the legacy rules and tested behavior; the
  new Python package scanning with `regions=["IN"]` matched the legacy
  `indian_pii` results over the evaluation/benchmark corpus after the
  `creditcard` → `credit_card` class-name mapping.
- `evaluation/` and `bench/` runners still exercise the legacy
  `indian_pii` / `js/indian-pii.js` baseline so historical pinned reports stay
  reproducible. Their tests remain in the suite.
- Presidio tests (`tests/test_presidio*.py`) exercise the legacy optional
  adapter and are skipped when Presidio is not installed.

Migrate new consumers to `@saferouter/pii-recognizers` /
`saferouter-pii-recognizers` and explicit filters; see
[`DOWNSTREAM_INTEGRATION.md`](DOWNSTREAM_INTEGRATION.md).

## Verification

```bash
# Python: new API/vector/region tests plus preserved legacy suites
python3 -m unittest discover -s tests -v

# JavaScript: shared vectors, API, region rules, noise hygiene, classic bundle
node --test js/test.mjs js/noise.test.mjs js/api.test.mjs \
  js/regions.test.mjs js/global-bundle.test.mjs

# Regenerate shared taxonomy and vectors after changing registry/rules
python3 scripts/build_taxonomy.py
python3 scripts/build_vectors.py
```
