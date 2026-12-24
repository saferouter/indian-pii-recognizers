# Gap analysis (pre-implementation audit)

Audited the repository at `e65e6dd` (v0.3.0): Python package
(`indian_pii/`), JavaScript implementation (`js/`), shared vectors,
Presidio adapter, validator suite, seeded noise corpus, benchmark, and CI.

## Existing strengths

- Pure standard-library Python core and dependency-free JavaScript core.
- Shared `js/vectors.json` parity suite and a filtered-noise corpus.
- Working Verhoeff (Aadhaar), Luhn (cards) and mod-36 (GSTIN) checks.
- Priority-ordered span claiming with binary-search overlap handling.
- Optional Presidio `PatternRecognizer` adapter with numeral normalisation.
- Pinned synthetic benchmark and deterministic detector-hygiene tests.

## Gaps and inconsistencies found

### 1. Missing or incomplete Indian identifiers

Present: email, credit card, Aadhaar, GSTIN, PAN, UPI/VPA, `+91` mobile,
bare mobile, ABHA (legacy 16-digit grouped shape only), IFSC, bank account.

Missing deterministically or structurally:

- Passport (1 letter + 7 digits).
- Voter ID / EPIC (3 letters + 7 digits).
- Driving licence (state + RTO + year + serial; 15 characters).
- CIN (21-character MCA company identifier).
- LLPIN (3 letters + hyphen + 4 digits).
- TAN (4 letters + 5 digits + 1 letter).
- DIN (8-digit Director Identification Number; context-required).
- IEC (10-digit numeric or PAN-shaped; context-required for the numeric form).
- UTR / financial transaction reference (12–22 alphanumeric; context-required).
- Landline numbers (STD code + subscriber; context-required).
- PIN code (6 digits, leading 1–8; context-required).
- Date of birth (valid calendar date; context-required; regional digits).
- Indian names (heuristic/context tier; NER remains optional).
- Indian residential addresses (heuristic/context tier; NER remains optional).
- ABHA address (`name@abdm` / `@sbx`) and official 14-digit ABHA number.
  The existing 16-digit shape is preserved for backward compatibility.
- Reliable standalone healthcare beneficiary formats beyond ABHA are not
  publicly standardised; only ABHA number/address are added.

### 2. Architecture and taxonomy gaps

- No common entity taxonomy: class names, Presidio `IN_<CLASS>` names and
  display/placeholder labels are scattered across modules.
- `Identifier.validated` hard-codes the checksum class tuple.
- Presidio maintains its own `_CONTEXT` map, diverging from
  `patterns.CONTEXT_KEYWORDS`.
- No per-class metadata for context-required detection, checksum status,
  category or jurisdiction.
- No jurisdiction-profile abstraction (and therefore no clean boundary for a
  future US/HIPAA profile).
- JavaScript exposes only `countMatches`; it has no span-level detection,
  redaction, metadata, or explicit strength/context-required exports, even
  though the requirement is consistent output across both implementations.
- JavaScript has no `abha` 14-digit form or new recognizers, and no shared
  taxonomy/entity names.

### 3. Presidio integration gaps

- Cannot enable/disable individual recognizers.
- Context keywords are hard-coded in `presidio.py`, not configurable per call.
- No helper to register into an existing `RecognizerRegistry` or to suppress
  overlapping Presidio built-ins (`EMAIL_ADDRESS`, `CREDIT_CARD`,
  `PHONE_NUMBER`), so duplicate results are easy to produce.
- No documented standalone install path for the adapter (only a brief
  README section).
- No tests for enable/disable, custom context, entity mapping, or duplicate
  suppression.

### 4. Multilingual gaps

- No optional NER adapter interface or evaluation harness.
- Names, addresses and regional-script names are documented as unsupported,
  but there is no documented way to plug an external model in without
  changing the core package or requiring downloads/network.
- No comparison/evaluation notes for Chitragupta PII Indic, Indic PII
  Redactor, or Hold My Data, including licensing/dependency constraints.

### 5. JavaScript / browser gaps

- No browser usage docs/examples beyond a short README snippet.
- No span-level API parity with Python (`detect`/`redact`), so offsets and
  normalised text cannot be tested across languages.
- No ReDoS regression tests for prospective new patterns or a documented
  adversarial-input budget.
- No browser/worker packaging guidance or feature-detect notes for new
  lookbehind/lookaround syntax.

### 6. Identifier-validation gaps

- ABHA number pattern only accepts a 16-digit legacy grouping; the official
  14-digit ABHA number is not recognised.
- UTR values are deliberately ignored; pure numeric UTRs fall into the broad
  `bank` class with no context distinction.
- PIN codes, DOB, names and addresses are not observed at all.
- `pan_valid` and `ifsc_valid` are exposed, but there are no structural
  validators for the new government/business identifiers.
- Some integrity rules (invalid state codes, implausible years) are absent.

### 7. Benchmark and CI gaps

- Corpus has 25 docs and 7 categories; lacks new identifiers, DOB/PIN,
  names/addresses, Hinglish, regional-script variants, additional hard
  negatives, and explicit invalid/valid/near-miss coverage.
- Report lacks F1, false-positive rate, per-entity precision/recall and
  model-comparison tooling; still reports the older summary fields.
- No comparison harness for Presidio built-in Indian recognizers.
- CI runs Python tests, Presidio conformance and JS tests, but has no
  linting/type-check step, no explicit parity check on the expanded vectors,
  and no multilingual adapter smoke test.
- No `CHANGELOG.md`; version is `0.3.0`.
- README does not include the full identifier feature matrix, architecture
  extension guide, browser examples, multilingual status, or benchmark
  limitations/update instructions.

## Constraints honoured

- Existing public Python and JavaScript APIs (`detect`, `redact`,
  `count_matches`, `Identifier`, `CLASSES`, `REGEX`, `PLACEHOLDERS`,
  validators, `SR.countMatches`, `SR.CLASSES`, `SR.REGEX`,
  `SR.canonicalize`, `SR.normalizeDigits`, validators) are preserved.
- No Presidio/spaCy/ML dependency is added to the core package.
- No invented checksum algorithms: structural validation is labelled as
  structural only.
- Over-matching remains the existing safe direction for broad classes; new
  ambiguous classes are context-gated rather than widening arbitrary numeric
  matches.
