# Contributing

Thanks for improving `@saferouter/pii-recognizers` / `saferouter-pii-recognizers`.
The JavaScript package is the primary, browser-native implementation; Python
must remain observably equivalent for all shared rules. Read
[`PARITY.md`](PARITY.md) before changing detection behavior.

## Repository layout

```text
js/
  index.js                 ESM entry; attaches globalThis.SR; default export
  core/                    normalization, context, engine, generated taxonomy data
  registry/                declarative RecognizerSpec registry
  global/                  email, credit_card, phone, iban
  regions/
    india/                 patterns, validators, 24 recognizers
    us/                    recognizers
    singapore/             recognizers
    eu/                    dates + one directory per country
  pii-recognizers.global.js  generated classic IIFE bundle (do not edit)
  noise.mjs, noise-corpus.mjs, *.test.mjs
python/
  saferouter_pii/
    core/                  normalization, context, engine
    registry/              RecognizerSpec registry
    global/                email, credit_card, phone, iban
    regions/               india/, us/, singapore/, eu/<country>/
shared/
  taxonomy.json            generated metadata (schema v1)
  vectors.json             generated shared parity vectors
scripts/
  build_taxonomy.py        regenerates taxonomy.json + js/core/taxonomy-data.js
  build_vectors.py         snapshots Python behavior into shared/vectors.json
tests/                     Python unit tests (new API + legacy suites)
docs/                      parity, gap analysis, contribution, downstream
evaluation/, bench/        preserved legacy baseline runners
indian_pii/, js/indian-pii.js  legacy compatibility artifacts (do not modify for new work)
```

## Design rules

- **Keep the core country-independent.** Country modules declare recognizers
  (regex, validator, canonicalizer, metadata, context/priority) and register
  them. Do not add country-specific branches to `core/` or the scanner.
- **Both languages change together.** A rule added to JavaScript must have an
  equivalent Python declaration (and vice versa), with matching id, entity
  type, category, region, countries, placeholder, aliases, priority, context
  keywords and validator semantics. Metadata is checked against the shared
  taxonomy.
- **One canonical class ID.** New IDs are lower snake_case (`us_routing_number`,
  `steuer_id`). Aliases are accepted on input/filter/canonicalize/lookup but
  results and count keys always use the canonical ID. Keep legacy aliases only
  where needed (for example `creditcard` → `credit_card`).
- **Metadata is part of the API.** Every recognizer declares a unique `id`, an
  `entity_type` (for example `US_SSN`), one of the valid categories
  (`identity`, `financial`, `tax_business`, `contact`, `healthcare`,
  `personal`), region (`GLOBAL`, `IN`, `US`, `SG`, `EU`), countries list
  (required for non-global recognizers; empty for globals except IBAN's
  applicability list), sensitivity, description, placeholder
  `<UPPER_SNAKE>`, priority and flags (`checksum_validated`,
  `context_required`, `requires_at`, `is_business_identifier`, `aliases`).
- **`validated` means checksum.** Set `checksum_validated: true` only when the
  validator verifies a deterministic checksum. Structural format checks stay
  `false`. Strength is separate: checksum-validated matches are strong;
  context-bearing classes need keywords; only set `context_required` when
  emitting without context would be unsafe.
- **No invented algorithms or over-claims.** Only implement rules you can test
  with synthetic valid and invalid values. Document structural-only rules and
  format limitations. Never use real personal data in tests.
- **Respect the shared string contract:** digit map, ECMAScript whitespace
  set, ASCII word boundaries, ASCII case folding, context window 40 and
  negative lookbehind 64. See `docs/PARITY.md` and the existing core helpers.

## Adding a recognizer

### 1. Add the rule and validator in both languages

For a country module, create/extend the files under
`js/regions/eu/<country>/` (or `js/regions/{us,singapore}/`) and the matching
Python package under `python/saferouter_pii/regions/...`. Keep regexes anchored
with ASCII boundaries as appropriate and avoid catastrophic backtracking (the
noise suite includes long-input ReDoS regression tests for new patterns).

In JavaScript, register through the registry:

```js
import { registerRecognizer } from '../../../registry/registry.js';

export function exampleValid(value) {
  const s = String(value).trim().toUpperCase();
  if (!/^[A-Z]{2}[0-9]{6}$/.test(s)) return false;
  // deterministic checksum here
  return true;
}

registerRecognizer({
  id: 'example_id',
  entityType: 'DE_EXAMPLE_ID',
  category: 'tax_business',
  region: 'EU',
  countries: ['DE'],
  sensitivity: 'high',
  description: 'Example German identifier (checksum checked)',
  regex: /(?<![A-Za-z0-9])[A-Z]{2}[0-9]{6}(?![A-Za-z0-9])/g,
  placeholder: '<DE_EXAMPLE_ID>',
  priority: 500, // choose carefully relative to existing priorities
  checksumValidated: true,
  validator: exampleValid,
  // Only when needed:
  // contextRequired: true,
  // contextKeywords: ['example', 'id'],
  // negativeContext: ['order', 'reference'],
  // requiresAt: false,
  // isBusinessIdentifier: true,
  // aliases: ['example'],
  // canonicalizer: (v) => String(v).trim().toUpperCase(),
  // strengthFn: (raw, window) => '...',
});
```

Export the validator/helpers from the country index if tests or consumers
should use them, and import/register the module from the region index or
`js/index.js` as the existing modules do.

In Python, register an equivalent `RecognizerSpec` in the module's
`recognizers.py` (imported from its `__init__.py`; package `regions/__init__.py`
imports every built-in region module). Use the same metadata and validator
semantics; `register_recognizer` validates duplicates, region, category and
required country declarations.

### 2. Choose priority and context deliberately

Recognizers are scanned in ascending priority; accepted spans are claimed and
never overlap. Higher-priority validated/narrow shapes should claim before
broad numeric classifiers. Adding a new numeric class can change claiming for
existing countries when no region filter is used: check cross-region behavior
and assign priority accordingly. Existing priority bands are documented in
`shared/taxonomy.json`; the India band starts at 100 for Aadhaar and ends at
900 for `bank`, globals are 10/20/30/600, and other regional modules sit
between. Use filters in tests and document any ambiguity.

For context behavior, reuse existing naming and predicates where possible.
Negative-context labels only examine the preceding 64 characters; positive
keywords check ±40 characters. A class with no keywords is strong by default.

### 3. Add tests and vectors

Add synthetic positive and negative cases in both suites:

- `js/regions.test.mjs` and `tests/test_regions.py` for direct validators,
  context gating, strength, canonicalization, filters and examples.
- Add shared parity cases to `NEW_CASES` in `scripts/build_vectors.py` (or
  curate `shared/vectors.json`), then regenerate. Existing vector snapshots
  are not recomputed automatically; add new cases for new behavior rather than
  relying on silent rewrites.
- Include negative shapes, checksum failures, boundary/context cases and, for
  digit-supporting classes, Unicode-digit examples. Avoid real PII.

### 4. Regenerate and verify

```bash
npm run build:taxonomy   # updates shared/taxonomy.json + js/core/taxonomy-data.js
npm run build:vectors    # updates shared/vectors.json from Python snapshots
npm run build:bundle     # rebuilds js/pii-recognizers.global.js (pinned esbuild)

# Full suites
python3 -m unittest discover -s tests -v
node --test js/test.mjs js/noise.test.mjs js/api.test.mjs \
  js/regions.test.mjs js/global-bundle.test.mjs
```

Keep Python syntax compatible with Python 3.9 (CI target) and JavaScript
compatible with Node 18+ tests / browser modern ESM; the bundle target is
ES2020. `npm run build` runs all three generators. Commit generated files
(`shared/taxonomy.json`, `js/core/taxonomy-data.js`, `shared/vectors.json`,
`js/pii-recognizers.global.js`) when behavior/metadata changes.

## Core changes

Core changes (normalization, context, engine, registry, redaction, counts)
must be mirrored in both `js/core` and `python/saferouter_pii/core`, with
parity tests in both languages. Keep the result contract keys stable; use
metadata/taxonomy for new metadata rather than ad-hoc result fields. Do not
use a language-specific regex or whitespace behavior without adding shared
contract tests. Do not add runtime dependencies or network calls.

## Legacy artifacts and releases

- `indian_pii/`, `js/indian-pii.js`, `js/vectors.json`, `evaluation/`,
  `bench/`, and the Presidio adapter are preserved baseline compatibility
  code. New work belongs in the new package; do not edit legacy files unless
  fixing a legacy-only test/build issue.
- The GitHub repository is now `saferouter/pii-recognizers` (old URLs
  redirect). Publication of the new package names remains a maintainer
  action; see README's Publication section. Do not publish from this
  repository without approval.
- When changing downstream-facing behavior (class IDs, result keys, default
  filters, bundle changes), update `docs/PARITY.md` and
  `docs/DOWNSTREAM_INTEGRATION.md` and note the breaking change.
