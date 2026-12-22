# Indian PII Recognizers

Detection and check-digit validation for Indian personal identifiers, in pure
Python. Built for developers who need to find PAN, Aadhaar, GSTIN, UPI IDs,
mobile numbers, ABHA, IFSC codes, bank accounts, emails and card numbers before
data leaves their system.

Most PII regex collections are US-centric. Indian identifiers have their own
shapes, their own check digits, and their own over-matching traps (a 10-digit
mobile looks like a bank account; every GSTIN embeds a PAN). This package
handles those explicitly.

- **No dependencies** for the core. Presidio integration is an optional extra.
- **Check digits, not just shapes:** Verhoeff for Aadhaar, Luhn for cards,
  mod-36 for GSTIN. A shape match that fails its check is rejected and can fall
  through to a broader class.
- **Priority-ordered span claiming:** a GSTIN is never also reported as a PAN,
  an email is never also reported as a UPI ID, a card is never also a bank
  account.

## What this is not

- It is not a surrogate or tokenisation scheme. It detects and redacts; it does
  not derive consistent stand-ins.
- It is not an NER model. Names, addresses and free text need contextual
  detection (for example Presidio with a trained model). This package is the
  rule-based tier that runs before it.

## The classes

| Class | Example | Extra validation |
|---|---|---|
| `email` | `rajesh@example.com` | shape |
| `creditcard` | `4111 1111 1111 1111` | Luhn |
| `aadhaar` | `2345 6789 0124` | Verhoeff |
| `gstin` | `27AAACR5055K1Z7` | mod-36 check character |
| `pan` | `ABCDE1234F` | shape (the last character's algorithm is not public) |
| `upi` | `rajesh@okhdfcbank` | shape |
| `mobile91` | `+91 98765 43210` | shape |
| `mobile` | `98765 43210` | shape |
| `abha` | `12-3456-7890-1234-56` | shape |
| `ifsc` | `HDFC0001234` | shape (`0` at position 5) |
| `bank` | `1234 5678 9012` | shape (deliberately broad) |

## Install

```bash
pip install indian-pii-recognizers            # core, no dependencies
pip install "indian-pii-recognizers[presidio]" # optional Presidio integration
```

Or from a checkout: `pip install .`

## Usage

```python
from indian_pii import detect, redact, count_matches

text = "Client PAN ABCDE1234F, UPI rajesh@okhdfcbank, card 4111 1111 1111 1111"

for ident in detect(text):
    print(ident.data_class, ident.text, ident.start, ident.end, ident.validated)
# pan ABCDE1234F 11 21 False
# upi rajesh@okhdfcbank 27 44 False
# creditcard 4111 1111 1111 1111 51 70 True

redact(text)
# 'Client PAN <PAN>, UPI <UPI_ID>, card <CREDIT_CARD>'

count_matches(text)
# {'counts': {'creditcard': 1, 'pan': 1, 'upi': 1}, 'total': 3}
```

Restrict the classes (priority order is still respected):

```python
detect(text, classes=["pan", "gstin"])
```

Any iterable of class names works — the argument is normalised to a set
once, so generators and views are fine. `None` means every class; an
explicitly empty selection selects nothing; an unknown name raises
`ValueError` rather than silently matching nothing.

Use your own placeholder:

```python
redact(text, placeholder="<masked>")
```

### Presidio

```python
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from indian_pii.presidio import build_recognizers

registry = RecognizerRegistry(recognizers=build_recognizers())
engine = AnalyzerEngine(registry=registry)
engine.analyze(text="PAN ABCDE1234F", language="en")
# entity IN_PAN
```

Each class is exposed as `IN_<CLASS>` (for example `IN_AADHAAR`).

## Design notes

- **Priority order** is `email, creditcard, aadhaar, gstin, pan, upi, mobile91,
  mobile, abha, ifsc, bank`. Earlier classes claim their spans first.
- **Over-matching is the safe direction.** The mobile rule also catches other
  grouped 10-digit numbers; the bank rule is broad on purpose. Pair this with a
  policy that decides what to do per class.
- **Canonicalisation** (`canonicalize`) gives the comparable form of a value
  (digits only, uppercase PAN/GSTIN, lowercase email/UPI), so two spellings of
  the same identifier compare equal.

## Match strength

Every accepted match carries a `strength`: `"strong"` or `"weak"`.

**`"strong"`** always means one of three specific things happened — nothing
more:

1. **Check-digit valid.** The digits pass the number's own checksum
   (Aadhaar's Verhoeff, a card's Luhn, GSTIN's check char). This is a
   property of the *string*, not of the world: a valid checksum does **not**
   mean the number was ever issued, belongs to anyone, or is in use. The
   check was designed to catch typos, and it does exactly that and nothing
   else.
2. **Context-confirmed.** A keyword (`account`, `a/c`, `IFSC`, `phone`,
   `call`, `ABHA`, `health id`, …) appears within ±40 characters of a
   shape-only match.
3. **Specific shape.** The pattern itself admits one interpretation —
   email, UPI IDs, +91-prefixed mobiles.

Everything else is **`"weak"`**: a shape-only *candidate* the patterns
cannot distinguish from an order id or a serial number.

- Shape-only classes — bank accounts, bare 10-digit mobiles, ABHA numbers —
  are weak unless context confirms them.
- An IFSC is strong when its four-letter prefix is uppercase — how real
  codes are written — or bank context is nearby. The shape is matched
  case-insensitively, so lowercase junk like `item0000001` is detected but
  counts as weak.
- A PAN is strong when its 4th character is a valid holder-type code
  (P, C, H, F, A, T, B, L, J, G) or a PAN keyword is nearby; the widely
  used example PAN `ABCDE1234F` is therefore weak.

Detection never changes: `redact()` redacts weak matches too — over-matching
is the safe direction. Use the field to triage:

```python
strong = [i for i in detect(text) if i.strength == "strong"]
count_matches(text)["strong_total"]
```

What the labels are **not**: a `strong` match is not a verification, and
`Identifier.validated` (true when a check digit accepted the digits) is not
registry lookup — no number here is validated against an official registry,
and this library is not affiliated with any government body. Say
"checksum-valid", "context-confirmed" or "shape-matched" in anything
customer-facing; do not say "verified" or "confirmed identity".

## Limitations

- Regex tiers cannot catch contextual PII (names, addresses, organisations).
- ABHA, bank accounts, UPI IDs and mobile numbers have no public check digit;
  their shapes are the whole test.
- Email matching bounds the local part at the RFC's 64 characters. A longer
  run still matches, but the reported span covers only its last 64
  characters — the bound is what keeps a single `@` in a long word run from
  making the scan quadratic.
- The PAN's final check character is not publicly specified, so a PAN match is
  structural only.
- Digits from common Indic scripts and fullwidth forms are normalised to ASCII
  before matching (Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil,
  Telugu, Kannada, Malayalam, Arabic-Indic, fullwidth). A match's `.text` is
  the normalised form; spans still align with the original string.
- The `email` and `upi` rules are skipped when the text contains no `@` — a
  guard against quadratic regex backtracking on large `@`-free inputs.
- Span claiming is near-linear in the number of matches, but a document dense
  with valid identifiers throughout (hundreds of thousands of them) still
  takes seconds to scan: per-match work — checksums and strength keywords —
  is the floor, not the claiming.
- Numeric classes use run-boundary matching, so a valid card followed by
  more digits in the same run (`4111 1111 1111 1111 9999`) is classified as a
  bank account, as is an Aadhaar at the start of a longer grouped run. They
  are still fully redacted: over-matching, not leakage. `bank` is unbounded
  on purpose, so a very long digit blob is one bank match.
- The JavaScript implementation uses lookbehind assertions: Safari 16.4+
  (2023), Firefox 78+, Chrome/Edge 62+. The Shadow AI Monitor extension
  targets Chrome 120+.

## JavaScript

`js/indian-pii.js` is the same rule set for browsers and service workers
(dependency-free, attaches to `globalThis.SR`). Both implementations are tested
against the shared vectors in `js/vectors.json`, so they cannot drift apart
silently.

```bash
node --test js/test.mjs js/noise.test.mjs
node js/noise.mjs          # false-positive report over the seeded corpus
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## About SafeRouter

[SafeRouter](https://saferouter.in) is an India-focused, self-hosted AI gateway
and data-governance control plane for regulated small businesses — RIAs, CA
firms, fintechs and healthtech teams. It runs inside the customer's own Indian
cloud VPC, enforces hard INR budgets per employee and masks Indian identifiers
before a prompt reaches any AI provider. This package is the detection tier
extracted from that masking pipeline, published so others working on Indian
PII protection can reuse it.

## License

Apache-2.0. See `LICENSE` and `NOTICE`. Extracted from SafeRouter's own masking
pipeline; not affiliated with any government body, and no registration number
is validated against an official registry.
