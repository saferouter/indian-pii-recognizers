# Python / JavaScript common contract

The Python package (`indian_pii`) and the JavaScript implementation
(`js/indian-pii.js`) share one detection contract. Shared vectors in
`js/vectors.json` are executed by both test suites and compare the full
observable result: ordered matches, classes, normalised text, offsets
(with explicit Python code-point to JavaScript UTF-16 conversion), strength,
validation, taxonomy metadata, canonical values, placeholders and redaction
output. The benchmark additionally checks full-detection parity over its
larger corpus (same fields, plus redacted output, over every document);
vector assertions remain the finer-grained gate and the benchmark a
broader regression net.
This document states the contract explicitly and lists the differences that
are intentional.

Anything not listed as intentional is a bug, not a compatibility guarantee.
The shared code points, classes, priority order, validators, context rules,
strength rules, placeholders and entity taxonomy are kept in lockstep.

## Shared contract

### Classes and selection

- Both expose the same classes in the same priority order:
  `email`, `creditcard`, `aadhaar`, `gstin`, `iec`, `pan`, `abha_address`,
  `upi`, `landline`, `mobile91`, `mobile`, `abha`, `ifsc`, `passport`,
  `voter_id`, `driving_licence`, `cin`, `llpin`, `tan`, `din`, `dob`,
  `address`, `pincode`, `name`, `utr`, `bank`.
- Earlier classes claim their spans before later ones. Validated and narrow
  shapes win over broad numeric shapes (for example a GSTIN is not also a
  PAN, an email is not also a UPI ID, and a card is not also a bank
  account).
- Only selected classes are scanned and participate in overlap resolution.
  An unselected higher-priority class never claims a span or suppresses a
  selected lower-priority class. For example, with `classes=["upi"]` on
  `"write to alice@bank.co.in"`, the UPI match `"alice@bank"` is returned;
  with all classes selected, email claims the full address and suppresses
  UPI.
- `classes` may be omitted/`None`/`undefined` (all classes), a bare class
  name string (one class), or any language-native iterable of class names.
  An explicitly empty selection selects nothing. Unknown class names raise
  an error (`ValueError` in Python, `Error` in JavaScript); non-iterable
  values raise `TypeError` in both.

### Matching, spans and strength

- Detection input is a string. Both implementations return accepted matches
  ordered left-to-right by start offset. Matches never overlap.
- `start` and `end` delimit `[start, end)` offsets in the caller's original
  string. `text` is the matched text after shared digit normalisation, so a
  Devanagari-digit match has ASCII `text` while its offsets still address
  the original characters.
- The shared digit-normalisation map covers Arabic-Indic, Extended
  Arabic-Indic, Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil,
  Telugu, Kannada, Malayalam and fullwidth decimal digits. No other Unicode
  digits are normalised; pattern matching only treats ASCII `0-9` as digits.
- Matching and structural validators use ASCII word boundaries
  (`[A-Za-z0-9_]`, equivalent to JavaScript `\b`). Case-insensitive cues
  and context keywords fold ASCII letters only, matching JavaScript `/i`
  for ASCII words (so `ſ`, `K`, `İ` and `ı` are not treated as `s`, `k` or
  `i`).
- Shared whitespace is the ECMAScript `\s` / `String.prototype.trim()` set:
  `U+0009`-`U+000D`, `U+0020`, `U+00A0`, `U+1680`, `U+2000`-`U+200A`,
  `U+2028`, `U+2029`, `U+202F`, `U+205F`, `U+3000`, `U+FEFF`. Python uses
  this explicit set rather than its narrower/different Unicode whitespace
  definition, so trimming, whitespace collapsing, validators, patterns and
  canonicalisation agree in both languages. In particular, `U+001C`-`U+001F`
  and `U+0085` are not whitespace under this contract.
- Validation is structural only, except Aadhaar (Verhoeff), payment cards
  (Luhn) and GSTIN (mod-36). `validated` is true only for accepted matches
  of those three checksum classes.
- Match `strength` is `"strong"` or `"weak"` with the same rules:
  checksum-validated means strong; PAN is strong for a valid holder-type
  fourth character or nearby `pan` context; IFSC is strong when its prefix is
  uppercase or banking context is nearby; other context-bearing classes need
  a nearby keyword to be strong; classes without context keywords are always
  strong.
- Context is searched in a window of 40 characters either side of a match.
  The context boundary class is `[A-Za-z0-9_\u0900-\u0D7F]` (covering the
  supported Indic script blocks); `name`, `dob`, `pincode`, `address`, `din`,
  `iec`, `utr` and `landline` are context-required and are not emitted
  without context.
- Explicit non-PII labels (`order`, `order_id`, `tracking`, `reference`,
  `timestamp`, `ts`, `sku`, `batch`, `utr`, etc.) disqualify shape-only
  candidates for `bank`, bare `mobile`, lowercase `ifsc` and `abha` when no
  positive context keyword is present. Negative labels are matched only in
  the 64 characters preceding the candidate, because they describe a
  following value; an uppercase IFSC prefix is strong on its own and is not
  disqualified. Checksum-failing Aadhaar/card shapes under nearby
  `aadhaar`/`card` wording are not reinterpreted as `bank`. A PAN with an
  invalid holder character (for example `ABCDE1234F`) under explicit
  documentation/example wording is rejected; a valid holder character is
  still detected. Positive context for the class wins over these guards.
- The `name` heuristic accepts two to four capitalised Latin tokens
  (including known titles such as `Dr.` and single-letter initials) or Indic
  script tokens for Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil,
  Telugu, Kannada and Malayalam, with matching local context keywords.
  Trailing sentence punctuation is excluded from `name` and `address` spans
  and rejected by their validators.
- The `@`-shaped classes (`email`, `upi`, `abha_address`) are skipped when
  the input contains no `@`.

### Validation, canonicalisation, metadata and redaction

- Every class has the same validator semantics, including structural checks
  for state codes, plausible years, date validity, ABHA groupings, context
  gating and the checksum algorithms above.
- Canonicalisation produces the same values: digits only for numeric
  identifiers, uppercase for alphanumeric codes, uppercase without
  separators for driving licences, lowercase for email/UPI/ABHA addresses,
  `+91` removed for mobile91, `+91` or a leading `0` removed for landlines,
  and whitespace-collapsed values for DOB, name and address (with name and
  address additionally lowercased).
- The same class metadata is exposed in both implementations:
  class name, entity type (`IN_<CLASS>`), category, placeholder, regex,
  validator, context keywords, context-required flag and checksum-validated
  flag. Entity types, categories, placeholders, default context keywords,
  context window, checksum classes and PAN holder characters are identical
  data.
- Redaction replaces every accepted match (weak matches included) with the
  class placeholder, a custom string, or a per-class mapping entry. A missing
  mapping key falls back to `<masked>`. Falsy text is returned unchanged.
- Shared vectors in `js/vectors.json` include expected `matches` and
  `redacted` output for every vector. `matches` is ordered and records the
  class, normalised match text, offsets, strength, validation status,
  entity type, category, canonical value and placeholder. Both suites also
  exercise custom-string redaction and mapping redaction, including the
  `<masked>` fallback for missing mapping keys. Vector offsets are Python
  code-point offsets; the JavaScript suite converts them to UTF-16 code
  units against the source text, so non-BMP cases are checked correctly.
  The benchmark's JS<->Python check compares full ordered detections over
  its larger corpus — spans, text, strength, validation, taxonomy,
  canonical values, placeholders and redacted output, with the same
  code-point/UTF-16 offset conversion — and supplements, not replaces,
  these vector assertions.

## Intentional differences

These are interface or runtime differences, not detection-rule differences.

### Language surface and naming

| Area | Python | JavaScript |
| --- | --- | --- |
| Packaging | importable package `indian_pii` | single IIFE attaching `globalThis.SR`; works as `<script>`, in classic service workers via `importScripts()`, and in Node |
| Span result | `Identifier` frozen dataclass | plain mutable object |
| Span fields | `start`, `end`, `text`, `data_class`, `strength`; `validated`, `entity_type`, `category` are properties | `start`, `end`, `text`, `dataClass`, `strength`, `validated`, `entityType`, `category` are own fields |
| `count_matches` result | `counts`, `total`, `strong_counts`, `strong_total` | `counts`, `total`, `strongCounts`, `strongTotal` |
| Span API | `detect(text, classes=None)`, `redact(text, placeholder=None)` | `SR.detect(text, classes)`, `SR.redact(text, placeholder)` |
| Count API | `count_matches(text)` | `SR.countMatches(text)` (preserved legacy name) |
| Error convention | `ValueError` / `TypeError` | `Error` (unknown class, check-digit helper errors) / `TypeError` (non-iterable `classes`) |
| Error messages | descriptive Python messages | JavaScript messages mirror them where practical, but message wording is not part of the contract |
| Regex objects | stateless compiled Python patterns in `REGEX` | scanner uses private `RegExp` objects; `SR.REGEX` and `SR.RECOGNIZERS[*].regex` return fresh clones per access; internal scans reset `lastIndex` before and after use |
| Regex spelling | Python spellings (`[0-9]`, `(?ai)`, explicit whitespace classes) | JavaScript spellings (`\d`, `/i`, `\s`, `\b`); semantics are the shared contract, not the source text |

### Metadata and helper surfaces

- **Python metadata:** `RECOGNIZERS` is a tuple of frozen `RecognizerSpec`
  objects (snake_case fields including `data_class`, `entity_type`,
  `context_keywords`, `context_required`, `checksum_validated`), with
  `RECOGNIZER_BY_CLASS` as a class-keyed lookup and `VALIDATORS` as a
  class-keyed validator map. Python also exports taxonomy descriptions
  (`ENTITY_DEFINITIONS`, `ENTITY_TAXONOMY`, `ENTITY_TYPES`, `CATEGORIES`)
  and `entity_type_for()`.
- **JavaScript metadata:** `SR.RECOGNIZERS` is a frozen class-keyed object
  whose entries expose camelCase `dataClass`, `entityType`, `category`,
  `placeholder`, `regex`, `validator`, `contextKeywords`, `contextRequired`
  and `checksumValidated`. JavaScript also exposes `SR.ENTITY_TYPES`,
  `SR.ENTITY_CATEGORIES`, `SR.PLACEHOLDERS`, `SR.CONTEXT_KEYWORDS`,
  `SR.CONTEXT_REQUIRED`, `SR.CONTEXT_WINDOW`, `SR.CHECKSUM_CLASSES`,
  `SR.PAN_HOLDERS`, `SR.CLASSES` and `SR.REGEX`; `SR.REGEX` and each
  recognizer's `regex` field return a fresh clone of the internal global
  `RegExp` per access. It does not expose Python's description-bearing
  `ENTITY_DEFINITIONS` / `ENTITY_TAXONOMY` objects or a `VALIDATORS` map
  (individual camelCase validator functions are available directly, and each
  recognizer's `validator` field exposes the same callable or `null`).
- **JavaScript-only helpers:** `SR.validMatch(className, raw)`,
  `SR.hasContext(className, window)`, `SR.hasNegativeContext(className,
  window)`, `SR.hasDocumentationContext(className, window)`,
  `SR.isDisqualified(className, raw, window, preceding)`,
  `SR.matchStrength(className, raw, window)` and `SR.normalizeDigits(text)`,
  plus the `SR.NEGATIVE_CONTEXT`, `SR.DOCUMENTATION_CONTEXT` and
  `SR.INVALID_FALLBACK_CONTEXT` tables. Python's equivalents live in
  `indian_pii.recognizers` / `indian_pii.validators` /
  `indian_pii.normalization` (with `normalize_digits` also re-exported from
  `indian_pii.detect`). `SR.validMatch` is fail-closed: an unknown class
  name (including inherited property names) returns `false`; known classes
  without a validator (such as email, UPI and mobile) return `true`; known
  classes with a validator return its boolean result.
- **Python-only helpers and features:** in `indian_pii.recognizers`,
  `compile_context_keywords()`, `has_context(..., keywords=...)`,
  `has_negative_context()`, `has_documentation_context()`,
  `is_disqualified(..., keywords=..., preceding=...)`, `context_keywords()`
  and `classify_strength()` support keyword overrides and integration
  callers; the optional Presidio integration
  (`indian_pii.presidio.build_recognizers` / `register_recognizers` /
  `get_match_metadata`) is also Python-only. There is no JavaScript Presidio
  adapter or per-call context keyword override.
- **Validator names:** Python functions are snake_case (`verhoeff_valid`,
  `verhoeff_check_digit`, `luhn_valid`, `luhn_check_digit`, `gstin_valid`,
  `gstin_check_char`, `pan_valid`, ...); JavaScript functions are camelCase
  (`SR.verhoeffValid`, `SR.verhoeffCheckDigit`, `SR.luhnValid`,
  `SR.luhnCheckDigit`, `SR.gstinValid`, `SR.gstinCheckChar`, `SR.panValid`,
  ...). They have the same return values and throw on the same invalid
  check-digit-helper inputs, with the language error types above.
- **Placeholder mappings:** Python checks `dict`; JavaScript checks any
  non-null object. Plain `{class: placeholder}` objects / `{"class":
  placeholder}` dicts behave identically. Arrays and other non-plain values
  as placeholders are outside the shared contract.

### String model and runtime boundaries

- **String offsets use the host language's index model.** Python offsets
  count Unicode code points; JavaScript offsets count UTF-16 code units.
  Both are valid for their own `text[start:end]` / `text.slice(start, end)`
  and agree for BMP text (including all supported Indic digit blocks). For
  text containing non-BMP characters before a match, numeric offsets will
  differ by the number of surrogate pairs, while the matched text and
  semantics remain the same.
- **Unicode case mappings come from the runtime.** `str.upper()` /
  `str.lower()` and `toUpperCase()` / `toLowerCase()` agree for ASCII and
  the supported scripts, but newer Unicode assignments can differ between
  the installed Python and JavaScript engine versions. Detection rules do
  not depend on case folding for non-ASCII cue characters; they use ASCII
  case folding as described above.
- **Non-string inputs are outside the common contract.** Detect treats
  non-strings as no-match in both implementations, and falsy text is
  returned unchanged by redaction. Validators and canonicalisation coerce
  inputs with Python `str()` versus JavaScript `String()`, so values such as
  `None`/`null` stringify differently; callers should pass strings.
- **Presidio is optional and Python-only.** The core package stays
  standard-library-only and the JavaScript file stays dependency-free; the
  Presidio adapter, its configuration options and entity mapping are
  Python-only additions.

## Verification

```bash
python3 -m unittest discover -s tests -v
node --test js/test.mjs js/noise.test.mjs
python3 bench/run.py   # includes JS<->Python full-detection parity
```
