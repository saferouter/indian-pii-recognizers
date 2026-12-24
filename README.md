# Indian PII Recognizers

[![test](https://github.com/saferouter/indian-pii-recognizers/actions/workflows/test.yml/badge.svg)](https://github.com/saferouter/indian-pii-recognizers/actions/workflows/test.yml)
[![License](https://img.shields.io/github/license/saferouter/indian-pii-recognizers)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.3.0-blue.svg)](pyproject.toml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)

Dependency-free detection, validation and redaction of Indian personal
identifiers — in Python and JavaScript.

Indian identifiers have formats and validation rules that generic, mostly
US-centric PII libraries often miss. A GSTIN contains a PAN. A mobile number
can look like a bank account. A 12-digit number is not necessarily a valid
Aadhaar. This package handles those shapes, check digits and over-matching
traps explicitly, for developers who need to find PAN, Aadhaar, GSTIN, UPI
IDs, mobile numbers, ABHA, IFSC codes, bank accounts, emails and card numbers
before data leaves their system.

- **No core dependencies** — the Python package uses the standard library
  only; the JavaScript implementation is dependency-free too.
- **Python and JavaScript** — the same detection rules, tested against shared
  vectors so they cannot drift apart silently.
- **Checksum-aware** — Verhoeff for Aadhaar, Luhn for cards, mod-36 for
  GSTIN. A shape match that fails its check is rejected and can fall through
  to a broader class.
- **Overlap-aware** — priority-ordered span claiming prevents the same text
  from being reported as multiple identifier types.
- **Redaction included** — replace detected values with standard or custom
  placeholders.
- **Optional Presidio integration** — expose the recognizers through
  Presidio's analyzer interface.

## What this is not

- It is not a surrogate or tokenisation scheme. It detects and redacts; it
  does not derive consistent stand-ins.
- It is not an NER model. Names, addresses and organisations need contextual
  detection (for example Presidio with a trained model). This package is the
  rule-based tier that runs before it.

## What it detects

| Class        | Example                | Validation                                        |
| ------------ | ---------------------- | ------------------------------------------------- |
| `email`      | `rajesh@example.com`   | Pattern                                            |
| `creditcard` | `4111 1111 1111 1111`  | Luhn checksum                                      |
| `aadhaar`    | `2345 6789 0124`       | Verhoeff checksum                                  |
| `gstin`      | `27AAACR5055K1Z7`      | Mod-36 check character                             |
| `pan`        | `ABCDE1234F`           | Structural pattern (the last character's algorithm is not publicly specified) |
| `upi`        | `rajesh@okhdfcbank`    | Pattern                                            |
| `mobile91`   | `+91 98765 43210`      | Pattern                                            |
| `mobile`     | `98765 43210`          | Pattern                                            |
| `abha`       | `12-3456-7890-1234-56` | Pattern                                            |
| `ifsc`       | `HDFC0001234`          | Pattern (`0` at position 5)                        |
| `bank`       | `1234 5678 9012`       | Broad numeric pattern (deliberately broad)         |

The `bank` and bare `mobile` patterns are deliberately broad. Match strength
helps distinguish likely identifiers from ambiguous numeric candidates.

## Install

The package is not yet published to PyPI. Install from a checkout of this
repository:

```bash
pip install .                                # core, no dependencies
pip install ".[presidio]"                    # optional Presidio integration
```

Python 3.9+ is required.

## Quick start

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

`classes` accepts any iterable of class names (it is normalised to a set
once, so generators and views are fine). `None` selects all classes; an
explicitly empty selection selects none. Unknown class names raise
`ValueError` rather than silently matching nothing. Priority order is still
respected within a restricted selection.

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
- An IFSC is strong when its four-letter prefix is uppercase — how real codes
  are written — or nearby banking context is present. The shape is matched
  case-insensitively, so lowercase junk like `item0000001` is detected but
  counts as weak.
- A PAN is strong when its fourth character is a valid holder-type code
  (P, C, H, F, A, T, B, L, J, G) or a PAN keyword is nearby; the widely used
  example PAN `ABCDE1234F` is weak in isolation.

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

## How detection works

### Priority-ordered span claiming

The recognizers run in this order:

```text
email → creditcard → aadhaar → gstin → pan
      → upi → mobile91 → mobile → abha → ifsc → bank
```

Earlier matches claim their text spans. This prevents common overlaps, such
as:

- A GSTIN also being reported as a PAN.
- An email also being reported as a UPI ID.
- A card number also being reported as a bank account.

### Canonicalisation

`canonicalize` produces comparable forms of identifiers:

- Numeric identifiers: digits only.
- PAN and GSTIN: uppercase.
- Email and UPI: lowercase.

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
the optional integration:

```bash
pip install ".[presidio]"
```

Register the recognizers:

```python
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from indian_pii.presidio import build_recognizers

registry = RecognizerRegistry(
    recognizers=build_recognizers()
)
engine = AnalyzerEngine(registry=registry)
results = engine.analyze(
    text="PAN ABCDE1234F",
    language="en",
)
```

Each identifier class is exposed as an `IN_<CLASS>` entity — `IN_PAN`,
`IN_AADHAAR`, `IN_GSTIN`, and so on. This makes the package usable as a
specialised Indian identifier layer alongside other Presidio recognizers.

## JavaScript

The JavaScript implementation is available at `js/indian-pii.js`. It is
dependency-free and attaches to `globalThis.SR`, making it suitable for
browser and service-worker environments.

The JavaScript API is deliberately count-oriented: `countMatches` returns
per-class counts and strong-match counts, not spans, and there is no
JavaScript redaction — span-level `detect`/`redact` are Python-side features.
This is the same call Shadow AI Monitor makes on-device before it decides
what to report.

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
```

The Python and JavaScript implementations share test vectors in
`js/vectors.json`, which keeps their detection behaviour aligned.

```bash
node --test js/test.mjs js/noise.test.mjs   # JavaScript test suite
node js/noise.mjs                           # seeded false-positive report
```

[Shadow AI Monitor](https://github.com/saferouter/shadow-ai-monitor) vendors
this file as its on-device detector.

## Limitations and design choices

This is a rule-based identifier detector, not a general-purpose PII or
identity-verification system.

- **Names, addresses and organisations** require contextual detection, such
  as NER. This package is intended to complement that layer.
- **No registry verification.** Checksum validation checks the structure of a
  value, not whether it exists in an official registry. ABHA, bank accounts,
  UPI IDs and mobile numbers have no public check digit; their shapes are the
  whole test.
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
  assertions: Safari 16.4+, Firefox 78+, Chrome/Edge 62+. SafeRouter's Shadow
  AI Monitor targets Chrome 120+.

## Tests and benchmarks

Run the Python test suite:

```bash
python3 -m unittest discover -s tests -v
```

Run the JavaScript test suite:

```bash
node --test js/test.mjs js/noise.test.mjs
```

`bench/` contains a precision/recall benchmark over a labelled corpus, with
its numbers pinned in the unit suite so detector changes cannot silently move
them:

```bash
python3 bench/run.py
```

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

This project was extracted from the Indian PII detection and masking work
developed for [SafeRouter](https://saferouter.in) — an India-focused,
self-hosted AI gateway and data-governance control plane for regulated small
businesses, which masks Indian identifiers before a prompt reaches any AI
provider.

It is published as an independent, reusable library for developers building
privacy, data-protection, logging and AI governance systems. It is not
affiliated with any government body.

## License

Apache-2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
