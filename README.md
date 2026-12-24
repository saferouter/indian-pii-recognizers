# Indian PII Recognizers

A standalone, dependency-free JavaScript library for detecting, validating and
redacting Indian personal information locally in browser extensions and service
workers. A matching Python implementation provides parity testing, server-side
reuse and optional Presidio integration.

## Why this project exists

This project was built first for client-side PII detection in browser
extensions.

In an extension such as SafeRouter Shadow AI Monitor, sensitive text can be
inspected and redacted in the browser before it is sent to an AI service.

That requires a detector which can run in the page or extension runtime
itself — without calling a detection server, starting a Python service, or
shipping a large NLP runtime.

Microsoft Presidio is a capable, extensible PII framework and already supports
a number of Indian identifiers. This project is not an attempt to replace
Presidio or reproduce its full feature set.

Its reason to exist is a different deployment target: a small, dependency-free
JavaScript detector that can be bundled directly into a browser extension and
run locally on text the extension is inspecting.

That standalone JavaScript implementation is the primary artifact published by
this repository. The Python implementation is a parity mirror rather than the
project's reason to exist: it shares the same recognition rules and test vectors
so JavaScript behaviour can be cross-checked, and the optional Presidio adapter
lets Presidio-based pipelines reuse those rules where useful.

Indian identifiers have formats and validation rules that generic PII libraries
may not cover consistently. A GSTIN contains a PAN. A mobile number can look
like a bank account. A 12-digit number is not necessarily a valid Aadhaar.

This library handles those shapes, check digits and over-matching traps
explicitly.

- **Standalone JavaScript** — `js/indian-pii.js` is dependency-free and
  browser-native: it runs in a page, extension or service worker without
  Python, a detection server or an NLP runtime.
- **Python parity mirror** — the Python package mirrors the same detection
  rules using the standard library only and is tested against shared vectors so
  the implementations cannot drift apart silently. The shared contract and the
  intentional language/runtime differences are documented in
  [`docs/PARITY.md`](docs/PARITY.md).
- **Checksum-aware** — Verhoeff for Aadhaar, Luhn for cards, mod-36 for
  GSTIN. A shape match that fails its check is rejected; depending on context,
  it may fall through to a broader class or be disqualified entirely.
- **Overlap-aware** — priority-ordered span claiming prevents the same text
  from being reported as multiple identifier types.
- **Redaction included** — replace detected values with standard or custom
  placeholders.
- **Optional Presidio integration** — expose the mirrored recognizers through
  Presidio's analyzer and anonymizer pipeline, with core metadata preserved.

## Intended use and scope

The primary use case is a local detection/redaction layer inside a browser
extension.

The extension supplies the text to inspect, calls the JavaScript API, and
decides what to do with the returned matches — for example, redact sensitive
spans before allowing a prompt or other content to leave the browser.

This library does not itself intercept browser traffic, modify web pages, or
enforce a network boundary; those responsibilities belong to the extension
that integrates it.

The JavaScript implementation is the primary published artifact and key
deployment feature. The Python mirror and Presidio support provide parity and
reuse for server-side applications, but are not prerequisites for the browser
use case.

If an application already runs Presidio in a suitable server-side environment,
using Presidio directly may be simpler. Choose this library when its
dependency-free, browser-native execution or its shared Python/JavaScript rules
are useful to your deployment.

## What this is not

- It is not a surrogate or tokenisation scheme. It detects and redacts; it
  does not derive consistent stand-ins.
- It is not an NER model. Names are bounded, context-required heuristics
  covering Latin and major Indic scripts; residential addresses cover Latin
  text. Lowercase Hinglish names, regional-script addresses, single-word
  names and organisations still need a trained NER model. This library is
  the rule-based tier that runs before it.

## What it detects

| Class             | Example                         | Validation / context                                      |
| ----------------- | ------------------------------- | --------------------------------------------------------- |
| `email`           | `rajesh@example.com`            | Pattern                                                   |
| `creditcard`      | `4111 1111 1111 1111`           | Luhn checksum                                             |
| `aadhaar`         | `2345 6789 0124`                | Verhoeff checksum                                         |
| `gstin`           | `27AAACR5055K1Z7`               | Mod-36 check character                                    |
| `iec`             | `0505001234`, `ABCDE1234F`      | Context required; 10 digits or PAN-shaped, structural     |
| `pan`             | `ABCDE1234F`                    | Structural (the last character's algorithm is not public) |
| `abha_address`    | `priya@abdm`, `12345678901234@sbx` | Pattern (`@abdm`, `@sbx`, legacy `@ndhm`)              |
| `upi`             | `rajesh@okhdfcbank`             | Pattern                                                   |
| `landline`        | `022-12345678`, `+91 80 2345 6789` | Context required; STD + subscriber shape               |
| `mobile91`        | `+91 98765 43210`               | Pattern                                                   |
| `mobile`          | `98765 43210`                   | Pattern                                                   |
| `abha`            | `12-3456-7890-1234`             | Official 14-digit grouping; legacy 16-digit `2-4-4-4-2` also accepted |
| `ifsc`            | `HDFC0001234`                   | Pattern (`0` at position 5)                               |
| `passport`        | `A1234567`                      | Structural; context upgrades, weak in isolation           |
| `voter_id`        | `ABC1234567`                    | Structural; context upgrades, weak in isolation           |
| `driving_licence` | `MH1420110012345`               | Structural: valid state code, issue year, 15 chars; context upgrades, weak in isolation |
| `cin`             | `U74999DL2015PTC123456`         | Structural: valid state code and year, 21 chars; context upgrades, weak in isolation |
| `llpin`           | `AAB-1234`                      | Structural; context upgrades, weak in isolation           |
| `tan`             | `ABCD12345E`                    | Structural; context upgrades, weak in isolation           |
| `din`             | `01234567`                      | Context required; 8 digits                                |
| `dob`             | `15/08/1990`                    | Context required; valid calendar date, ~1900-today       |
| `address`         | `12 MG Road, Pune`              | Context required; bounded Latin-script street-cue heuristic |
| `pincode`         | `411001`                        | Context required; 6 digits, leading 1-8                   |
| `name`            | `Rahul Sharma`, `राहुल शर्मा`   | Context required; bounded capitalised Latin/Indic-script heuristic |
| `utr`             | `RATN00001234567890`            | Context required; 12-22 alphanumerics containing a digit  |
| `bank`            | `1234 5678 9012`                | Broad numeric pattern (deliberately broad)                |

Only Aadhaar (Verhoeff), cards (Luhn) and GSTIN (mod-36) have public checksum
algorithms here. Every other validator checks shape or plausible structure
only; it does not prove that an identifier was issued or is active.

The `bank` and bare `mobile` patterns are deliberately broad. Match strength
helps distinguish likely identifiers from ambiguous numeric candidates.
Context-required classes (`din`, `iec`, `utr`, `landline`, `pincode`, `dob`,
`name`, `address`) are not reported at all unless a relevant keyword appears
within ±40 characters; this keeps arbitrary 8-digit runs, six-digit numbers,
dates and names from becoming PII tokens. Shape-only `bank`, bare `mobile`,
lowercase `ifsc` and `abha` candidates preceded by an explicit non-PII label
(`Order ID`, `"ts":`, `tracking reference`, CSV `order_id`/`utr` headers,
`SKU`, `batch identifier`) are rejected unless positive context for the class
is present; checksum-failing card/Aadhaar shapes under their own cue are not
reinterpreted as bank accounts, and invalid-holder example PANs under
documentation wording are rejected.

## Install

The standalone JavaScript implementation is `js/indian-pii.js`; copy or bundle
it directly, with no package install required.

The Python parity mirror is not yet published to PyPI. Install it from a
checkout of this repository:

```bash
pip install .                                # Python parity mirror, no dependencies
pip install ".[presidio]"                    # optional Presidio adapter
```

Python 3.9+ is required for the Python mirror.

## Quick start

For the primary browser-extension use case, load `js/indian-pii.js` and use the
`SR` API — see [JavaScript](#javascript). The Python parity mirror exposes the
same rules:

```python
from indian_pii import detect, redact, count_matches

text = (
    "Client PAN ABCDE1234F, "
    "UPI rajesh@okhdfcbank, "
    "card 4111 1111 1111 1111"
)

# Detect identifiers
for item in detect(text):
    print(
        item.data_class,
        item.text,
        item.start,
        item.end,
        item.validated,
        item.strength,
    )
# pan ABCDE1234F 11 21 False strong
# upi rajesh@okhdfcbank 27 44 False strong
# creditcard 4111 1111 1111 1111 51 70 True strong

# Redact detected values
print(redact(text))
# Client PAN <PAN>, UPI <UPI_ID>, card <CREDIT_CARD>

# Count matches by class
print(count_matches(text))
# {'counts': {'pan': 1, 'upi': 1, 'creditcard': 1}, 'total': 3,
#  'strong_counts': {'pan': 1, 'upi': 1, 'creditcard': 1}, 'strong_total': 3}
```

(The PAN above is `strong` because the `PAN` keyword sits within its context
window; the same value in isolation would be weak — see
[Match strength](#match-strength-and-validation).)

Use a custom placeholder when needed:

```python
redact(text, placeholder="<masked>")
# 'Client PAN <masked>, UPI <masked>, card <masked>'
```

Restrict detection to selected classes:

```python
detect(text, classes=["pan", "gstin"])
```

`classes` accepts a bare class name or any iterable of class names (it is
normalised to a set once, so generators and views are fine). `None` selects
all classes; an explicitly empty selection selects none. Unknown class names
raise `ValueError` rather than silently matching nothing. Priority order is
still respected within a restricted selection, and only selected classes
take part in overlap resolution: an unselected higher-priority class never
suppresses a selected class (for example, selecting `["upi"]` on
`"write to alice@bank.co.in"` returns the UPI match `"alice@bank"`).

## Match strength and validation

Every accepted match has a strength of either `"strong"` or `"weak"`.

**Strong** means at least one of these conditions is satisfied:

1. **Checksum-valid** — the identifier passes its applicable checksum, such
   as Aadhaar's Verhoeff or a card's Luhn check. This is a property of the
   *string*, not of the world: the check was designed to catch typos, and it
   does exactly that and nothing else.
2. **Context-confirmed** — a relevant keyword (`account`, `a/c`, `IFSC`,
   `phone`, `call`, `ABHA`, `health id`, …) appears within ±40 characters of
   a shape-based match.
3. **Specific pattern** — the pattern has a relatively unambiguous
   interpretation, such as an email, a UPI ID or a `+91`-prefixed mobile
   number.

**Weak** means the pattern matches, but the available information cannot
confidently distinguish it from an ordinary number or identifier-like
string:

- Bare 10-digit mobile numbers are weak unless nearby context supports them.
- Bank account candidates are weak unless context supports them.
- ABHA candidates are weak unless context supports them.
- Passport, Voter ID, Driving Licence, CIN, TAN and LLPIN shape matches are
  weak unless a relevant keyword is nearby; they are still reported so a
  policy can triage them.
- `din`, `iec`, `utr`, `landline`, `pincode`, `dob`, `name` and `address` are
  context-required: no match is emitted without nearby context.
- An IFSC is strong when its four-letter prefix is uppercase — how real codes
  are written — or nearby banking context is present. The shape is matched
  case-insensitively, so lowercase junk like `item0000001` is detected weak in
  isolation and rejected when an explicit SKU/order label precedes it.
- A PAN is strong when its fourth character is a valid holder-type code
  (P, C, H, F, A, T, B, L, J, G) or a PAN keyword is nearby; the widely used
  example PAN `ABCDE1234F` has an invalid holder character and is weak in
  isolation (and rejected under explicit documentation/example wording).

Inspect strong matches:

```python
strong = [
    item for item in detect(text)
    if item.strength == "strong"
]
print(count_matches(text)["strong_total"])
```

**Important distinction:** strength is a detection confidence category, not
identity verification. `validated` indicates that an applicable check digit
passed. Neither means that an identifier was issued, is active, or belongs to
a particular person. No identifier is checked against an official government
or financial registry.

For customer-facing descriptions, use terms such as *checksum-valid*,
*context-confirmed* and *pattern-matched*. Do not describe a match as a
verified identity.

Detection never changes with strength: `redact()` redacts weak matches too —
over-matching is the safe direction. Use the field to triage.

Each match also carries its normalised taxonomy fields: `entity_type`
(`IN_<CLASS>`, matching Presidio entity names) and `category` (`identity`,
`financial`, `tax_business`, `contact`, `healthcare` or `personal`). Python
exposes the full metadata registry as `RECOGNIZERS` / `RECOGNIZER_BY_CLASS`;
JavaScript exposes `SR.RECOGNIZERS` with the same fields. These describe how a
match was produced; they are not registry verification.

## How detection works

### Priority-ordered span claiming

The recognizers run in this order:

```text
email → creditcard → aadhaar → gstin → iec → pan
      → abha_address → upi → landline → mobile91 → mobile
      → abha → ifsc → passport → voter_id → driving_licence
      → cin → llpin → tan → din → dob → address → pincode
      → name → utr → bank
```

Earlier matches claim their text spans. This prevents common overlaps, such
as:

- A GSTIN also being reported as a PAN.
- An email also being reported as a UPI ID.
- A card number also being reported as a bank account.

### Canonicalisation

`canonicalize` produces comparable forms of identifiers:

- Numeric identifiers: digits only (`+91` is stripped from `mobile91` first).
- PAN, GSTIN, IFSC, Passport, Voter ID, CIN, LLPIN, TAN, IEC, UTR: uppercase.
- Driving licence: uppercase with separators removed.
- Email, ABHA address and UPI: lowercase; landline strips `+91`/leading `0`.
- DOB: whitespace-normalised; names and addresses: whitespace-normalised,
  lowercase.

This allows differently formatted versions of the same identifier to be
compared.

### Indic digit normalisation

Digits from common Indic scripts and fullwidth forms are normalised to ASCII
before matching: Arabic-Indic and its extended form, Devanagari, Bengali,
Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada, Malayalam, and fullwidth
digits. So `२३४५` detects like `2345`.

The returned `.text` is normalised, while match spans remain aligned with the
original input string (the map is 1:1 per character).

## Presidio integration

The package can expose its recognizers through Microsoft Presidio. Install
the optional integration (Presidio is never a dependency of the core
package):

```bash
pip install ".[presidio]"
```

The extra installs `presidio-analyzer` and `presidio-anonymizer`.

### AnalyzerEngine

Create a registry with the Indian recognizers and a real Presidio engine:

```python
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_analyzer.nlp_engine import NoOpNlpEngine
from indian_pii.presidio import (
    build_recognizers,
    get_match_metadata,
)

registry = RecognizerRegistry(
    recognizers=build_recognizers(),
    supported_languages=["en"],
)
engine = AnalyzerEngine(
    registry=registry,
    # The Indian recognizers run the core detection logic themselves and do
    # not need spaCy tokens; NoOpNlpEngine avoids downloading a model.
    nlp_engine=NoOpNlpEngine(
        [{"lang_code": "en", "model_name": "noop"}]
    ),
    supported_languages=["en"],
)
text = "PAN ABCDE1234F and aadhaar 2345 6789 0124"
results = engine.analyze(text=text, language="en")

for result in results:
    meta = get_match_metadata(result)
    print(result.entity_type, result.score, result.start, result.end, meta)
# IN_PAN 0.5 4 14 IndianPIIMatchMetadata(data_class='pan', ...)
# IN_AADHAAR 0.5 27 41 IndianPIIMatchMetadata(data_class='aadhaar', ...)
```

The recognizers can also be added to an existing Presidio registry (one
using spaCy or another NLP engine) with `register_recognizers`:

```python
from indian_pii.presidio import register_recognizers

added = register_recognizers(
    registry,
    classes=["pan", "aadhaar", "gstin", "email", "mobile91", "ifsc"],
    suppress_builtin_overlaps=True,
)
```

By default `register_recognizers` only adds recognizers. With
`suppress_builtin_overlaps=True` it removes Presidio's overlapping built-ins
(`EMAIL_ADDRESS`, `CREDIT_CARD`, `PHONE_NUMBER`, `IBAN_CODE` and the built-in
Indian Aadhaar/GSTIN/PAN/Passport/Voter recognizers) for the selected classes
and language, so the same span is not reported twice. Custom recognizers and
non-overlapping built-ins are left untouched. When you mix this package with
other Presidio recognizers, use `suppress_builtin_overlaps=True` and/or pass
an explicit `entities=[...]` list to `engine.analyze()` to keep overlap and
user-controlled conflict resolution predictable.

### Entities, selection and configuration

Each identifier class is exposed as an `IN_<CLASS>` entity — `IN_PAN`,
`IN_AADHAAR`, `IN_GSTIN`, and so on — with the same taxonomy entity type and
category as the native API. `build_recognizers()` accepts per-call
configuration:

```python
recognizers = build_recognizers(
    language="en",
    # Confidence scores for core "strong" and "weak" matches. They reflect
    # match strength only; weak_score defaults to half of score.
    score=0.6,
    weak_score=0.3,
    # Enable only selected classes (priority order is preserved); use
    # exclude=[...] instead/as well to turn individual classes off.
    classes=["pan", "aadhaar", "gstin", "email", "mobile91"],
    # Replace the shared context keywords for selected classes in this call.
    context_keywords={"pincode": ["zip", "postal code"]},
    # Rename entities when integrating with an existing taxonomy.
    entity_map={"pan": "IN_PAN_NUMBER"},
)
```

Selection and exclusion work exactly as in `detect(text, classes=...)`:
only selected classes are scanned and participate in span claiming, so
excluding `email` lets a selected `upi` recognizer claim
`alice@bank` inside `alice@bank.co.in`, and excluding `aadhaar` lets `bank`
claim a 12-digit number. Unknown class names raise `ValueError`.

Custom context keywords control context-required gating (DIN, PIN code, DOB,
name, address and so on), match strength and the context list exposed on the
recognizer. Passing an empty list removes all context keywords for that
class (so a context-required class will not match); omitted classes keep
their shared defaults.

### Metadata, validation and scores

Detection, structural and checksum validation, context gating, digit
normalisation, overlap claiming and strength classification all come from the
core `detect()` implementation. Each Presidio `RecognizerResult` preserves the
core metadata in
`result.recognition_metadata["indian_pii"]` (which survives normal
`AnalyzerEngine.analyze()` calls). `get_match_metadata(result)` returns a
typed `IndianPIIMatchMetadata` view with:

- `data_class` (`"pan"`, `"aadhaar"`, ...) and `entity_type` (`IN_<CLASS>`),
- `presidio_entity_type` (the final entity name, including `entity_map`),
- `category` (`identity`, `financial`, `tax_business`, `contact`,
  `healthcare`, `personal`),
- `strength` (`"strong"` or `"weak"`) and `validated` /
  `checksum_validated` (true only for accepted Aadhaar, card and GSTIN
  checksum matches),
- `canonical` (the comparable form from `canonicalize`) and `placeholder`.

`result.score` is derived from core match strength only: a strong match gets
`score` (default `0.5`) and a weak match gets `weak_score` (default half of
`score`). It is **not** a checksum-validation flag: a checksum-validated
Aadhaar and a structurally valid PAN both receive the configured strong
score, while invalid checksums are rejected before a result is created.
Presidio's default context enhancer is also held back by the adapter's
metadata, so scores stay stable and context is already reflected by core
strength. Set `return_decision_process=True` on `engine.analyze()` to retain
the explanation, including `validation_result` for checksum classes and a
textual strength note.

Overlapping matches are resolved with the same priority-ordered span
claiming as the native API, so results from this package never overlap each
other. Offsets are valid against the caller's original text, including for
Indic and fullwidth digit input. Presidio's `AnalyzerEngine` may reorder
results by score; sort by `start` if you need document order. The native
`detect()` API uses placeholders such as `<PAN>` and `Identifier` objects,
while the Presidio path reports `IN_PAN`-style entity types and metadata.

### AnonymizerEngine

`presidio-anonymizer` works directly with the analyzer results:

```python
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

anonymizer = AnonymizerEngine()
anonymized = anonymizer.anonymize(text=text, analyzer_results=results)
print(anonymized.text)
# 'PAN <IN_PAN> and aadhaar <IN_AADHAAR>'

custom = anonymizer.anonymize(
    text=text,
    analyzer_results=results,
    operators={
        "IN_PAN": OperatorConfig("replace", {"new_value": "[PAN]"}),
        "IN_AADHAAR": OperatorConfig(
            "mask",
            {"chars_to_mask": 4, "masking_char": "*", "from_end": True},
        ),
        "IN_EMAIL": OperatorConfig("redact", {}),
    },
)
```

Default conflict resolution is unambiguous for this package's results because
overlapping spans were already claimed by core priority. Presidio's
`AnonymizerEngine` merges adjacent same-entity results separated only by
spaces by default; pass `merge_entities_with_spaces=False` if two neighbouring
identifiers must keep separate placeholders. If you mix in other Presidio
recognizers that produce overlapping spans, pass `conflict_resolution` (or
filter with `engine.analyze(..., entities=[...])`) explicitly.

## JavaScript

The JavaScript implementation is available at `js/indian-pii.js`. It is
dependency-free and attaches to `globalThis.SR`, making it suitable for
browser and service-worker environments.

`SR.countMatches` remains the count-oriented API used by Shadow AI Monitor.
Span-level `SR.detect(text[, classes])` and `SR.redact(text[, placeholder])`
are also available with the same fields and claiming order as the Python
implementation, and the shared vectors in `js/vectors.json` include expected
spans for the expanded classes.

Load the file, then use the `SR` namespace it attaches: a `<script src>` tag
in a page, `importScripts()` in a classic service worker, or — in Node — an
import of the file followed by `globalThis.SR`:

```js
// Node (ESM): import the file for its side effect, then read globalThis.SR
await import('./js/indian-pii.js');
const SR = globalThis.SR;

const result = SR.countMatches(
  'PAN ABCDE1234F, card 4111 1111 1111 1111, aadhaar 2345 6789 0124'
);
console.log(result);
// {
//   counts:       { creditcard: 1, aadhaar: 1, pan: 1 },
//   total: 3,
//   strongCounts: { creditcard: 1, aadhaar: 1, pan: 1 },
//   strongTotal: 3
// }
```

(`counts` keys follow the priority order above, not the order the values
appear in the text. Strength works as in Python: the PAN here is strong
because the `PAN` keyword is within its context window.)

The checksum validators are exposed directly:

```js
SR.luhnValid('4111111111111111');    // true
SR.verhoeffValid('234567890124');    // true
SR.gstinValid('27AAACR5055K1Z7');    // true
SR.gstinValid('27AAACR5055K1Z8');    // false
SR.canonicalize('pan', 'abcde1234f'); // 'ABCDE1234F'
SR.normalizeDigits('card ４１１１ १२३४'); // 'card 4111 1234'

// Span-level parity with Python
const found = SR.detect('Passport No: A1234567, PIN 411001');
// [{dataClass:'passport', start:13, end:21, strength:'strong', ...}, ...]
SR.redact('Passport No: A1234567, PIN 411001');
// 'Passport No: <PASSPORT>, PIN <PINCODE>'
```

The Python and JavaScript implementations share test vectors in
`js/vectors.json`, which pin full ordered matches, offsets, canonical
values, placeholders, redaction output and strength/validation fields.

`SR.REGEX` and `SR.RECOGNIZERS[*].regex` return fresh global `RegExp` clones
on each access, so mutating `lastIndex` on a public regex cannot affect
detection. `SR.validMatch(className, raw)` is fail-closed: unknown class
names return `false` (known classes without a validator, such as `email`,
return `true`).

```bash
node --test js/test.mjs js/noise.test.mjs   # JavaScript test suite
node js/noise.mjs                           # seeded false-positive report
```

[Shadow AI Monitor](https://github.com/saferouter/shadow-ai-monitor) vendors
this file as its on-device detector.

## Limitations and design choices

This is a rule-based identifier detector, not a general-purpose PII or
identity-verification system.

- **Names and addresses are heuristic.** The `name` and `address` classes are
  bounded, context-required heuristics. `name` matches two to four capitalised
  Latin words (allowing title abbreviations and initials) or words in
  Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada and
  Malayalam, with local keywords such as `नाम` and `பெயர்`; trailing sentence
  punctuation is excluded from the span. Lowercase Hinglish forms such as
  `naam rahul sharma`, regional-script addresses, single-word names and
  organisations are not classified and need an NER model instead.
- **No registry verification.** Checksum validation checks the structure of a
  value, not whether it exists in an official registry. ABHA, bank accounts,
  UPI IDs, mobile and landline numbers and the newer structural identifiers
  have no public check digit; their shapes are the whole test.
- **Healthcare identifiers.** ABHA number (official 14-digit grouping plus the
  legacy 16-digit grouping) and ABHA address (`@abdm`, `@sbx`, legacy
  `@ndhm`) are supported. Other healthcare beneficiary formats are not
  publicly standardised, so none are invented here.
- **Context-required recall trade-off.** Ambiguous new shapes need nearby
  context. A bare eight-digit DIN, six-digit PIN, date of birth, UTR, line or
  unlabelled name/address is intentionally not classified.
- **Ambiguous numbers.** Bank accounts and bare mobile numbers are
  deliberately broad. Context and match strength help with triage.
- **PAN validation.** The final check character's algorithm is not publicly
  specified, so PAN detection is structural.
- **Redaction policy.** Weak matches are redacted too. This favours avoiding
  missed sensitive data over minimising false positives.
- **Long numeric runs.** Numeric classes use run-boundary matching, so a
  valid card followed by additional digits in the same run
  (`4111 1111 1111 1111 9999`) may be classified as a broader bank-account
  match. It is still fully redacted.
- **Large inputs.** Span claiming is near-linear in the number of matches,
  but extremely dense documents still require time for checksum and context
  evaluation — per-match work is the floor, not the claiming.
- **Email matching.** The local part is bounded at the RFC's 64 characters.
  In an unusually long word run, only the last 64 characters are included in
  the reported span — the bound keeps a single `@` from making the scan
  quadratic. The `email` and `upi` rules are additionally skipped when the
  text contains no `@`, a guard against backtracking on large `@`-free
  inputs.
- **JavaScript compatibility.** The implementation uses lookbehind
  assertions: Safari 16.4+, Firefox 78+, Chrome 62+ and Edge 79+. SafeRouter's
  Shadow AI Monitor targets Chrome 120+.

## Accuracy evaluation

`evaluation/` is an independent accuracy evaluation framework, separate from
the shared Python/JavaScript parity vectors and from the regression-oriented
benchmark in `bench/`.

### Corpus and labelling methodology

`evaluation/corpus.json` is a hand-authored, synthetic corpus of 87 documents
with 78 labelled entities covering all 26 supported classes. It deliberately
includes:

- clear positives for every class;
- context-dependent examples (DIN, IEC, UTR, landline, DOB, pincode, name,
  address) and their context-free counterparts;
- ambiguous examples where an identifier-shaped token is a tracking number,
  order ID, batch code, documentation example, or bare reference;
- difficult negatives (checksum-invalid Aadhaar/GSTIN/card numbers,
  timestamp logs, UUID/hex, lowercase IFSC-like SKUs, ordinary dates, and
  digit runs without context);
- mixed-language and Indian-script documents (Devanagari, Bengali, Gujarati);
- Unicode digit variants for every digit script supported by normalisation
  (Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada,
  Malayalam, Arabic-Indic, Extended Arabic-Indic and fullwidth), plus a
  mixed-script PAN;
- overlapping and adjacent entities, including GSTIN/PAN, email/UPI,
  card/bank, Aadhaar/bank, IEC/bank, address+pincode, same-class neighbours
  and astral emoji offsets.

Each label records the exact entity class and exact `start`/`end` offsets
into the original document text, plus a `surface` string that is verified
against `text[start:end]`. Offsets are Unicode code-point offsets; the
JavaScript runner converts its UTF-16 offsets to code points before scoring.
Labels were authored from the synthetic document scenario — never generated
by running the recognizers. All values are synthetic or appropriately
de-identified examples; the corpus contains no real personal information.

### Metrics and matching rules

Both Python (`evaluation/run.py`) and JavaScript (`evaluation/run.mjs`) score
the same corpus independently:

- **Strict exact matching**: a true positive requires both the exact class and
  exact `start`/`end` span. One-to-one matching is exact-first; remaining
  predictions are false positives and remaining labels are false negatives.
- **Partial-span matches**: same-class overlapping spans that are not exact
  are reported separately with overlap length and ratios, and still count as
  one FP and one FN under strict metrics.
- **Class-mismatch overlaps**: overlapping spans with a different class are
  reported separately (including whether the span is identical) and also
  count as FP + FN under strict metrics.
- Per entity class, per corpus category and overall micro/macro precision,
  recall and F1 are computed from TP/FP/FN counts. Zero denominators are
  reported as `0.0`. Macro averages are over classes with an expected or
  predicted entity.
- Every false positive and false negative is inspectable individually in
  `failures.false_positives`, `failures.false_negatives`,
  `failures.partial_matches` and `failures.class_mismatches`, with document
  id, span, source/surface text, strength and match kind; per-document detail
  is in `documents`.
- **Redaction correctness** compares `redact(text)` against a redaction
  derived independently from the hand-labelled spans and canonical
  placeholders (`redaction.exact_rate`). A separate
  `surrounding_text_preserved` check reconstructs redaction from the emitted
  spans to verify that non-redacted surrounding text and offsets were not
  corrupted (`redaction.offset_errors` reports any invalid/overlapping span).
  When placeholders collide across classes (for example `mobile` and
  `mobile91` both use `<PHONE_NUMBER>`), class metrics still distinguish the
  classification while redaction compares placeholder output.

### Running the evaluation

Run both implementations against the shared corpus and print Markdown:

```bash
python3 evaluation/run.py
```

Other entry points:

```bash
python3 evaluation/run.py --json                 # machine-readable report
python3 evaluation/run.py --engine python        # one engine only
python3 evaluation/run.py --engine javascript    # delegates to Node
node evaluation/run.mjs --json                   # standalone JS report
python3 evaluation/run.py --output-dir /tmp/evaluation-report  # report.json + report.md
python3 -m unittest evaluation.test_evaluation -v          # evaluation tests
```

Evaluation tests live in `evaluation/` and are intentionally not part of the
ordinary `tests/` suite. Reports are deterministic (no timestamps or machine
paths; corpus SHA-256 is included). The original Phase 5 report is preserved
unchanged for comparison at
[`evaluation/reports/report.json`](evaluation/reports/report.json) and
[`evaluation/reports/report.md`](evaluation/reports/report.md); the current
Phase 5.1 report is
[`evaluation/reports/phase-5.1-report.json`](evaluation/reports/phase-5.1-report.json)
and
[`evaluation/reports/phase-5.1-report.md`](evaluation/reports/phase-5.1-report.md).
Writing `--output-dir evaluation/reports` directly would overwrite the
preserved baseline; write to a temporary directory and save as
`phase-5.1-report.json`/`.md` when refreshing the current report. The combined
report also compares Python and JavaScript detections, redaction output and
metrics; the current corpus reports zero differences.

### Phase 5 baseline (preserved)

On the checked-in corpus both implementations originally produced (strict
exact match):

- **75 TP, 12 FP, 3 FN**, precision **0.862**, recall **0.962**, F1 **0.909**;
  **2 partial-span matches** and **0 class-mismatch overlaps**.
- **Redaction**: 75/87 documents exactly match label-derived redaction; all
  87 preserve surrounding text and offsets relative to emitted spans, with
  zero offset errors.
- **Python/JavaScript parity**: 0 detection, redaction or metric diffs over 87
  documents and 87 predictions.

The baseline failures were sentence-final punctuation included in `name` and
`address` spans (`Priya Verma.`, `221B Baker Street, Mumbai.`), a missed
Devanagari name (`राहुल शर्मा`), weak false positives for shape-ambiguous
non-PII tokens (tracking/order/batch/reference numbers, epoch-millisecond log
timestamps, lowercase IFSC-like SKUs, Luhn/Verhoeff-invalid numbers falling
through to `bank`), and a strong false positive for the invalid-holder example
PAN under “PAN format” wording.

### Phase 5.1 current results

Both implementations now produce (strict exact match):

- **78 TP, 0 FP, 0 FN**, precision **1.000**, recall **1.000**, F1 **1.000**;
  **0 partial-span matches** and **0 class-mismatch overlaps**.
- **Redaction**: 87/87 documents exactly match label-derived redaction; all
  87 preserve surrounding text and offsets relative to emitted spans, with
  zero offset errors.
- **Python/JavaScript parity**: 0 detection, redaction or metric diffs over 87
  documents and 78 predictions.

The improvements preserve true positives and are covered by regression tests
(`tests/test_phase5_1_accuracy.py`, `js/test.mjs` and shared vectors):

- Negative labels preceding a value (`Order ID`, `"ts":`, `tracking
  reference`, CSV `order_id`/`utr` headers, `SKU`, `batch identifier`)
  disqualify shape-only `bank`/`mobile`/`ifsc`/`abha` candidates when no
  positive context is present. Only text before the candidate is considered,
  so a trailing word like “reference” cannot suppress a real identifier.
- Checksum-failing card/Aadhaar shapes under explicit `card`/`aadhaar`
  wording are not reinterpreted as `bank`; invalid-holder example PANs under
  documentation wording are rejected.
- Trailing sentence punctuation is excluded from `name` and `address` spans
  while title abbreviations (`Dr.`) and initials (`A.`) remain part of names.
- Indic-script names are detected with local context keywords and accurate
  code-point offsets.

These numbers remain corpus-specific and synthetic: clearing this evaluation
is a regression signal, not a real-world precision/recall claim.

### Limitations

- The corpus is small, synthetic and curated for coverage of every class and
  failure mode; it is not a random sample of real documents. Metrics are
  useful for regression tracking and shortcoming inspection, not as
  real-world precision/recall claims. There are no confidence intervals or
  prevalence-adjusted estimates.
- Ambiguous documents encode an annotation decision about whether a shaped
  token is PII in that scenario; another annotator could reasonably disagree.
  Such labels are accompanied by notes in the corpus.
- Redaction exactness is strictly coupled to detection: a missed entity or
  false positive makes the document's label-derived redaction differ. The
  surrounding-text check validates the redaction operation relative to
  emitted spans, not whether the emitted spans were semantically right.
- The corpus is synthetic and deterministic; add cases to `corpus.json`
  explicitly (with hand-written labels) rather than generating labels from
  recognizer output. Do not change detection rules merely to improve scores
  — report shortcomings first.

## Tests and benchmarks

Run the Python test suite:

```bash
python3 -m unittest discover -s tests -v
```

Run the JavaScript test suite:

```bash
node --test js/test.mjs js/noise.test.mjs
```

`bench/` contains the regression-oriented precision/recall benchmark over a
labelled corpus, with its numbers pinned in the unit suite so detector
changes cannot silently move them:

```bash
python3 bench/run.py
```

The separate independent accuracy evaluation is described in
[Accuracy evaluation](#accuracy-evaluation) and can be run with
`python3 evaluation/run.py`.

## Contributing

Contributions are welcome, especially:

- Additional Indian identifier formats.
- Better handling of ambiguous numeric patterns.
- False-positive and false-negative test cases.
- Performance improvements.
- Consistency between the Python and JavaScript implementations.

Please include tests and examples with changes to detection rules.

## Security

Security issues should be reported privately rather than disclosed through
public issues. Contact: contact@saferouter.in — see
[`SECURITY.md`](SECURITY.md).

## Project origin

This project grew out of Indian PII detection and masking work for SafeRouter,
including its browser extension, Shadow AI Monitor.

The extension needs to inspect text locally, in the browser, so it can identify
and redact sensitive information before that information is submitted to an AI
provider.

This repository keeps the recognizer reusable rather than coupling it to one
extension.

This repository publishes that standalone JavaScript implementation as an
independent, reusable library for developers building browser extensions and
other privacy, data-protection, logging and AI governance systems. The matching
Python implementation is included as a parity mirror and optional Presidio
adapter, not as a new Python PII framework. It is not affiliated with any
government body.

## License

Apache-2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
