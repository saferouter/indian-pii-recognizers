# SafeRouter PII Recognizers

`@saferouter/pii-recognizers` (JavaScript) and `saferouter-pii-recognizers`
(Python) are a dependency-free, browser-native PII detection, validation and
redaction library built on a country-independent core. Global recognizers
(email, payment cards, dates of birth, international phone, IBAN) sit
alongside modular country recognizers for India, the United States, Singapore
and individual European countries.

The JavaScript package is the primary artifact: it is an ESM module with no
runtime dependencies that runs in a browser page, extension, service worker
or Node.js. The Python package mirrors the same rules and observable result
contract and is checked against the JavaScript implementation with shared
vectors and a shared taxonomy.

> **Status:** this refactor introduces new package names, a new import layout
> and canonical class IDs (for example `credit_card` instead of `creditcard`).
> The old `indian_pii/` Python package and `js/indian-pii.js` classic bundle are
> still present in this repository for legacy tests, evaluation, benchmarks
> and downstream compatibility, but are deprecated and are not part of the new
> shared contract. The repository is now
> [`saferouter/pii-recognizers`](https://github.com/saferouter/pii-recognizers)
> (old URLs redirect). Publication of the new package names remains a
> maintainer task (see [Publication](#publication)).

## Why this project exists

Detection and redaction must run where sensitive content already lives. In a
browser extension, prompts, pasted text, files and OCR output can be inspected
locally without sending their contents to a detection service. That requires a
small runtime with no server, no model download and no network dependency.

SafeRouter PII Recognizers provide the rule-based tier for that job:

- **Browser-native JavaScript** — ESM modules, no runtime dependencies, works
  offline. Importing the entry point also attaches the compatibility namespace
  to `globalThis.SR` for bundled classic scripts.
- **Python parity** — the Python package uses the standard library and shares
  the taxonomy and test vectors with JavaScript.
- **Checksum-aware** — Verhoeff (Aadhaar), Luhn (cards, Swedish personnummer),
  mod-36 (GSTIN), mod-97 (IBAN, French NIR, Belgian register number), mod-11
  and other country checks are implemented where the public algorithm is
  deterministic. A shape match that fails validation is rejected or falls
  through according to that recognizer's rules.
- **Overlap-aware** — recognizers are scanned in deterministic priority order;
  accepted spans claim text so one identifier is not reported multiple times.
- **Context-aware** — ambiguous shapes can require nearby keywords, and
  explicit non-PII labels (order IDs, timestamps, tracking numbers, etc.) can
  disqualify shape-only candidates.
- **Redaction and counting** — returns ordered matches with canonical values,
  validation and strength metadata, or aggregate per-class counts only.
- **Modular by country** — Europe is never treated as one country recognizer;
  each supported European country has its own module.

This library does not transport, intercept or store data. It does not replace
a trained NER model for unstructured names and addresses, and a format or
checksum match does not prove that an identifier was issued or belongs to a
real person.

## Package layout

```
js/
  index.js                  ESM entry, named exports and globalThis.SR
  core/                     normalization, context, engine, generated taxonomy data
  registry/                 RecognizerSpec-style registry and metadata
  global/                   email, credit_card, dob, phone, iban
  regions/
    india/                  all 23 Indian classes
    us/                     US recognizers
    singapore/              Singapore recognizers
    eu/
      germany/ france/ italy/ spain/ netherlands/
      poland/ finland/ portugal/ belgium/ sweden/
  noise.mjs, noise-corpus.mjs, *.test.mjs
python/
  saferouter_pii/
    core/                   normalization, context, engine
    registry/               RecognizerSpec registry and metadata
    global/                 email, credit_card, dob, phone, iban
    regions/                india, us, singapore, eu/<country>
shared/
  taxonomy.json             generated metadata for every recognizer
  vectors.json              generated shared test vectors
scripts/
  build_taxonomy.py         regenerates shared/taxonomy.json + js/core/taxonomy-data.js
  build_vectors.py          regenerates shared/vectors.json
tests/                      Python tests (new API plus legacy regression suites)
docs/                       parity, limitations/gaps, contribution and downstream integration
```

The pre-refactor modules (`indian_pii/`, `js/indian-pii.js`, `js/vectors.json`)
are retained only as legacy compatibility artifacts.

## Installation

The packages are not published yet under their new names:

- npm `@saferouter/pii-recognizers` requires ownership of the `@saferouter`
  scope on npm.
- PyPI `saferouter-pii-recognizers` is not yet registered.

From a checkout, use the packages directly:

```bash
# JavaScript (ESM; Node >= 18 for tests, browser modern ESM)
node --input-type=module -e "import('./js/index.js').then(m => console.log(m.detect('PAN ABCDE1234F')))"

# Python
PYTHONPATH=python python3 -c 'import saferouter_pii as sp; print(sp.detect("PAN ABCDE1234F"))'

# Or install the Python package from the checkout
python3 -m pip install .            # installs saferouter_pii (legacy indian_pii stays source-only)
python3 -m pip install ".[presidio]" # optional legacy Presidio extra
```

For a project-local JavaScript dependency, point npm at the checkout or copy
the `js/` tree; there are no runtime dependencies to install.

## JavaScript usage

```js
import SR, {
  detect,
  redact,
  countMatches,
  getRecognizers,
  knownRegions,
  knownCountries,
} from '@saferouter/pii-recognizers';

const text = 'Mail priya@example.com, PAN ABCDE1234F, SSN 123-45-6789';

// All eligible recognizers (globals + every region/country).
for (const m of detect(text)) {
  console.log(m.class, m.start, m.end, m.text, m.strength, m.validated);
}

// Restrict to India + globals, or to a country module + globals.
const india = detect(text, { regions: ['IN'] });
const us = detect(text, { countries: ['US'] });
const indiaOnly = detect(text, { regions: ['IN'], includeGlobal: false });

// Aliases are accepted on input: `creditcard` resolves to `credit_card`.
const cards = detect('card 4111 1111 1111 1111', { classes: ['creditcard'] });

// Aggregate counts only (safe to forward downstream).
const summary = countMatches(text, { regions: ['IN'] });
// {
//   counts: { email: 1, pan: 1, bank: 1 },
//   total: 3,
//   strongCounts: { email: 1, pan: 1 },
//   strongTotal: 2,
//   strong_counts: { ... }, strong_total: 2
// }

// Redaction: default placeholders, a fixed string, or a per-class map.
redact('PAN ABCDE1234F');                       // "PAN <PAN>"
redact('PAN ABCDE1234F', '[X]');                // "PAN [X]"
redact('PAN ABCDE1234F', { pan: '[PAN]' });     // "PAN [PAN]"
redact('PAN ABCDE1234F', { regions: ['IN'] });  // options as second argument

// Metadata discovery: every enabled recognizer under the same filters.
const enabled = getRecognizers({ regions: ['EU'], classes: ['steuer_id', 'dni'] });
console.log(knownRegions());  // ['GLOBAL', 'IN', 'US', 'SG', 'EU']
console.log(knownCountries()); // ['BE', 'DE', ..., 'US']
```

### Browser and classic-script use

`js/index.js` is an ESM module. Loading it in a browser module context or
bundling it with any ESM-capable bundler works offline. Importing it attaches
a compatibility namespace to `globalThis.SR` with `detect`, `redact`,
`countMatches`, `CLASSES`, `REGEX`, `RECOGNIZERS`, `PLACEHOLDERS`,
`ENTITY_TYPES`, `ENTITY_CATEGORIES`, validators and `canonicalize`.

A consumer that requires a classic script (for example a Chrome extension
background/offscreen page that loads `src/pii-classes.js` with `<script>` or
`require`) can use the committed classic build
[`js/pii-recognizers.global.js`](js/pii-recognizers.global.js), or rebuild it
locally from `js/index.js` with the pinned esbuild command:

```bash
npm run build:bundle
# npx --yes esbuild@0.28.2 js/index.js --bundle --format=iife --target=es2020 \
#   --banner:js="/* @saferouter/pii-recognizers — classic global build ... */" \
#   --outfile=js/pii-recognizers.global.js
```

The generated IIFE has no network, timer or runtime module-loading dependency
and exposes `globalThis.SR`:

```html
<script src="js/pii-recognizers.global.js"></script>
<script>
  SR.detect('PAN ABCDE1234F', { regions: ['IN'] });
  SR.countMatches('PAN ABCDE1234F', { regions: ['IN'] });
</script>
```

`js/global-bundle.test.mjs` loads the committed file in an isolated `vm`
context and checks parity with the ESM entry point. See
[`docs/DOWNSTREAM_INTEGRATION.md`](docs/DOWNSTREAM_INTEGRATION.md) for the
Shadow AI Monitor migration and [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md)
for changing or rebuilding recognizers.

## Python usage

```python
import saferouter_pii as sp

text = "Mail priya@example.com, PAN ABCDE1234F, SSN 123-45-6789"

for item in sp.detect(text):
    print(item["class"], item["start"], item["end"], item["text"],
          item["strength"], item["validated"], item["canonical"])

india = sp.detect(text, regions=["IN"])
us = sp.detect(text, {"countries": ["US"], "include_global": False})
cards = sp.detect("card 4111 1111 1111 1111", classes=["creditcard"])

summary = sp.count_matches(text, regions=["IN"])
# {"counts": {"email": 1, "pan": 1, "bank": 1}, "total": 3,
#  "strong_counts": {"email": 1, "pan": 1}, "strong_total": 2}

sp.redact("PAN ABCDE1234F")                         # 'PAN <PAN>'
sp.redact("PAN ABCDE1234F", "[X]")                  # 'PAN [X]'
sp.redact("PAN ABCDE1234F", {"pan": "[PAN]"})       # 'PAN [PAN]'
sp.redact("PAN ABCDE1234F", regions=["IN"])

print(sp.get_recognizers(regions=["EU"], classes=["steuer_id", "dni"]))
print(sp.known_regions(), sp.known_countries())
print(sp.canonicalize("iban", "de89 3704 0044 0532 0130 00"))
```

`detect` accepts either keyword filters (`regions=`, `countries=`, `classes=`,
`include_global=`) or a single mapping `{"regions": ..., "countries": ...,
"classes": ..., "include_global": ..., "includeGlobal": ...}`. The positional
second argument also accepts a legacy class name or iterable of class names.
`Match` is a `dict` subclass with attribute aliases (`item.data_class`,
`item.entity_type`, `item.start`, etc.) for code written against the old
`Identifier` object.

## Filtering semantics

Both languages implement the same rules:

| Option | Meaning |
| --- | --- |
| no `regions` and no `countries` | All registered regional/country recognizers are eligible. |
| `regions` | List of top-level regions: `GLOBAL`, `IN`, `US`, `SG`, `EU`. `EU` selects every EU country module (all 11); it is not a country recognizer itself. |
| `countries` | List of ISO country codes that have modules (`IN`, `US`, `SG`, `BE`, `DE`, `ES`, `FI`, `FR`, `IT`, `NL`, `PL`, `PT`, `SE`). `EU` is not a country and raises an error. |
| `regions` and `countries` together | **Union** of the selected regional/country modules (not intersection). Example: `{regions: ['IN'], countries: ['DE']}` selects India + Germany. |
| `classes` | Intersects the selected scope; accepts canonical IDs and aliases such as `creditcard`. Unknown class names raise `ValueError` (Python) / `Error` (JavaScript). |
| `include_global` / `includeGlobal` | Defaults to `true`. Set to `false` to exclude global recognizers (`email`, `credit_card`, `iban`, `dob`, `phone`) independently of regional selection. Passing both spellings is an error. |
| explicitly empty `regions: []` or `countries: []` | Selects nothing from that dimension (it does **not** mean "all"). Global recognizers still remain eligible unless `include_global: false`. |
| `classes: []` | Selects no classes at all, regardless of region/country filters. |

The same filters apply to `detect`, `redact`, `countMatches`/`count_matches`,
`getRecognizers`/`get_recognizers`, and `selectRecognizers`/`select_recognizers`.
Unknown option keys, unknown regions/countries, or duplicate options raise
errors rather than being ignored. Non-iterable filter values raise `TypeError`.
Generators and other single-pass iterables are accepted.

Because no filter enables every region, use an explicit filter (for example
`{regions: ['IN']}`) when you need legacy India-only behaviour. With every
region enabled, higher-priority recognizers win shared shapes: for example a
hyphenated 9-digit SSN is claimed by US `ssn` (priority 330) rather than by
India `bank` (priority 900); with an India-only filter it is a weak `bank`
candidate as before.

## Result contract

Every accepted match has these fields in both languages (JavaScript property
names; Python uses the same dictionary keys):

| Field | Description |
| --- | --- |
| `class` | Canonical class ID, e.g. `pan`, `steuer_id`, `credit_card`. |
| `entity_type` | Stable taxonomy label, e.g. `IN_PAN`, `DE_STEUER_ID`, `CREDIT_CARD`. |
| `category` | One of `identity`, `financial`, `tax_business`, `contact`, `healthcare`, `personal`. |
| `region` | Top-level region: `GLOBAL`, `IN`, `US`, `SG` or `EU`. |
| `countries` | ISO country applicability list (empty for most globals; IBAN lists its applicable countries; regional recognizers list their country). |
| `start`, `end` | Half-open offsets `[start, end)` into the original input. Python uses Unicode code-point offsets; JavaScript uses UTF-16 code-unit offsets. |
| `text` | Matched text after shared digit normalization (for example Devanagari digits become ASCII in `text`, while offsets still address the original input). |
| `strength` | `"strong"` or `"weak"` — confidence tier, not proof of issuance. |
| `validated` | `true` only when the recognizer has a checksum and that checksum passed. Structural matches without a public checksum stay `false`. |
| `canonical` | Comparable normalized value (digits only, uppercase, separators removed, whitespace-collapsed, etc. as appropriate). |
| `placeholder` | Default redaction label, e.g. `<PAN>`, `<US_SSN>`, `<IBAN>`. |

Legacy aliases: Python `Match` exposes `data_class`, `entity_type`, `type` and
mapping keys as attributes. JavaScript adds non-enumerable `dataClass` and
`entityType` getters so `Object.keys` and JSON still show only the contract
fields.

### Validation, strength and confidence

- **Structural validity** means the shape and any deterministic format rules
  passed (for example PAN holder character, state codes, dates). It does not
  prove that the number was issued.
- **`validated`** is reserved for checksum-backed classes: for example
  Aadhaar (Verhoeff), `credit_card` (Luhn), GSTIN (mod-36), IBAN (mod-97 +
  country length), US routing number, NRIC/FIN/UEN, and the European
  checksum identifiers. It is `false` for structural-only recognizers.
- **`strength`** is a triage signal. Checksum-validated matches are strong.
  PAN is strong with a valid holder-type fourth character or nearby `pan`
  context. IFSC is strong with an uppercase bank prefix or banking keyword.
  Other context-bearing classes are strong only when a nearby keyword is in
  the ±40-character window; classes without context keywords are strong.
  Ambiguous bare shapes such as a random 10-digit number are weak.
- **Context gating**: some classes require context to emit at all (for
  example Indian `din`, `iec`, `utr`, `landline`, `pincode`, `dob`, `name`,
  `address`; US SSN/ITIN/EIN/passport/DL/bank; Singapore passport/bank; etc.).
  Explicit non-PII labels (order IDs, timestamps, tracking references, SKUs)
  disqualify shape-only candidates; positive context wins over an incidental
  negative label except for the documented invalid-PAN example guard.

## Recognizers by region

There are **53** recognizers: 5 global, 23 India, 8 US, 6 Singapore and 11
European (spread across 10 country modules). Metadata for every item,
including priority, description, placeholder, aliases and flags, is in
`shared/taxonomy.json` and returned by `getRecognizers`/`get_recognizers`.

### Global (5)

| Class | Example / shape | Validation |
| --- | --- | --- |
| `email` | `priya@example.com` | Pattern; skipped if input has no `@` |
| `credit_card` (alias `creditcard`) | `4111 1111 1111 1111` | Luhn checksum |
| `iban` | `DE89 3704 0044 0532 0130 00` | Mod-97 + country length for 85 listed countries; global with country applicability |
| `dob` (alias `date_of_birth`) | `DOB 25/12/1990` | Context required; calendar-validated (leap years, month lengths); ambiguous day/month order preserved — see [Dates of birth](#dates-of-birth) |
| `phone` | `+44 20 7946 0958` | E.164-style `+` international shape; 7–15 digits |

### Dates of birth

`dob` is a global recognizer: date formats, ordering conventions and labels
vary by country and language, so detection is context-gated rather than
country-specific. It supports `DD/MM/YYYY`, `MM/DD/YYYY`, `YYYY/MM/DD`,
`DD-MM-YYYY`, `MM-DD-YYYY`, `YYYY-MM-DD`, `DD.MM.YYYY`, `YYYY.MM.DD`,
`DD Month YYYY`, `Month DD, YYYY`, `Month DD YYYY`, `DD-MMM-YYYY`,
`MMM DD, YYYY`, common abbreviated month forms and month names in English,
Hindi, German, French, Spanish, Italian, Portuguese, Dutch and Polish.
Two-digit years and dates without a year are not matched.

Detection rules:

- **Context required.** A valid-looking date is never reported as a DOB by
  itself; an explicit label must be within the shared context window: `DOB`,
  `D.O.B.`, `Date of Birth`, `Birth Date`, `Born`, `जन्म तिथि`, `जन्म तारीख`
  and further European equivalents. Explicit labels yield
  `strength: "strong"`; generic ones (`born`, `जन्म`, ...) yield `"weak"`.
- **Ambiguity is preserved.** Dates such as `04/05/1990` where both
  `DD/MM` and `MM/DD` readings are valid get `date_ambiguous: true`,
  `date_format: "DD/MM/YYYY|MM/DD/YYYY"` and **no canonical value**
  (`canonical: null`); the original text and offsets are always kept.
  Values over 12 resolve the ordering (`13/05/1990` is day-first,
  `05/13/1990` month-first); equal day/month is unambiguous.
- **Transaction labels are excluded.** The nearest *preceding* label names
  the date, so dates after `Invoice date`, `Transaction date`, `Booking`,
  `Expiry`, `Valid until`, `Issued on`, `Appointment`, `Employment`, ...
  are never classified as DOB even when a DOB label appears elsewhere in the
  window. Each date candidate is associated with its own label using its
  actual position, so repeated identical dates in one window (`DOB:
  01/02/1990; Invoice date: 01/02/1990`) are classified independently: the
  DOB-labelled date is kept, the transactional one suppressed.
- **Strength is label-specific.** The `strong`/`weak` classification follows
  the label of the specific date candidate (its nearest preceding label, or
  the nearest following one), not the strongest label elsewhere in the
  window: `born 25/12/1990; DOB 15/08/1990` reports the first date as weak
  and the second as strong.
- **Calendar validation.** Month lengths and leap years are checked
  (`29/02/1992` passes, `29/02/1991` and `31/04/1990` do not); matches are
  reported with `validated: true`.
- **Future dates.** A DOB cannot be in the future; historical dates are
  valid. Both defaults are configurable.
- **Configurable locale and plausibility.** `configureDob({...})` (JS) /
  `configure_dob({...})` (Python) accepts:
  - `dayFirst` / `day_first`: `null` (default, ambiguity-preserving), `true`
    (prefer day-first) or `false` (prefer month-first) — for callers who
    know the document locale;
  - `minAge`/`maxAge` or `min_age`/`max_age`: optional age plausibility
    bounds in years (default: none — no global age range is imposed);
  - `allowFuture` / `allow_future`: accept future dates (default `false`);
  - `now`: reference "today" (`{ year, month, day }` object in JS,
    `datetime.date` in Python) for deterministic behaviour.
  `dobConfig()`/`dob_config()` reads the configuration,
  `resetDobConfig()`/`reset_dob_config()` restores defaults, and
  `parseDateOfBirth`/`parse_date_of_birth` exposes the structured
  interpretation.

  **Configuration precedence:** per-call options override the module-wide
  configuration, which overrides the defaults. Per-call configuration is
  passed through the detection options —
  `detect(text, { recognizerOptions: { dob: { dayFirst: true } } })` (JS) or
  `detect(text, {"recognizer_options": {"dob": {"day_first": True}}})`
  (Python; a `recognizer_options=` keyword is also accepted, and
  `date_of_birth` works as the key) — so concurrent callers can use different
  date-order preferences and age bounds without affecting one another.
  `configureDob`/`configure_dob` remain for callers who want to set
  **application-wide defaults** — they are not intended for tenant-specific
  or request-specific configuration; use per-call `recognizerOptions` /
  `recognizer_options` for those. Per call, the effective configuration is
  resolved once before any candidate is inspected, so every hook of the call
  works from the same snapshot even if other threads change the shared
  defaults mid-detection. Only the `dob` (or `date_of_birth`) key is
  consumed; keys must name a registered recognizer and values must be
  objects with the same keys as `configureDob`.

DOB matches additionally carry `original` (the digit-normalised source
text), `date_format` and `date_ambiguous`. Unicode decimal digits are
normalised as everywhere else, so `जन्म तिथि १५/०८/१९९०` matches with the
same offsets as its ASCII form.

### India (23)

`aadhaar` (Verhoeff), `gstin` (mod-36), `iec` (context), `pan`, `abha_address`,
`upi`, `landline` (context), `mobile91`, `mobile`, `abha`, `ifsc`, `passport`,
`voter_id`, `driving_licence`, `cin`, `llpin`, `tan`, `din` (context),
`address` (context, heuristic), `pincode` (context), `name` (context,
heuristic), `utr` (context), `bank`. Priorities are preserved from the legacy
implementation; `bank` is the lowest Indian layer so narrower accepted shapes
win overlap claiming. Dates of birth moved to the global layer (`dob`
above), which also covers Hindi labels.

### United States (8)

`ssn` (structural SSA rules, context required), `itin` (structural, context),
`ein` (structural prefix rules, context, business identifier), `us_passport`
(9 digits or `C` + 8 digits, context), `us_drivers_license` (heuristic shapes
for CA/FL/IL/NY/TX/PA, context), `us_routing_number` (9-digit ABA checksum and
prefix range), `us_phone` (NANP area/exchange rules; `+1` or phone context),
`us_bank_account` (8–17 digits, context required).

### Singapore (6)

`nric` (S/T series, checksum), `fin` (F/G/M series, checksum), `uen`
(business/entity, checksum validated, business identifier), `sg_phone`
(`+65` or bare 6/8/9 prefix; bare requires phone context), `sg_passport`
(E/K prefix, format only, context required), `sg_bank_account` (9–12 digits,
no national checksum, context required).

### European Union (11, one module per country)

| Country | Class | Example / validation |
| --- | --- | --- |
| Germany (`DE`) | `steuer_id` | `86095742719` — ISO 7064 MOD 11,10 |
| France (`FR`) | `nir` | `121127713123250` — date/department format + mod-97 key |
| Italy (`IT`) | `codice_fiscale` | `RSSMRA85T10A562S` — 16-char format and check character |
| Spain (`ES`) | `dni`, `nie` | `12345678Z` / `X1234567L` — mod-23 letter |
| Netherlands (`NL`) | `bsn` | `123456782` — 11-test checksum |
| Poland (`PL`) | `pesel` | `44051401359` — birth date + checksum |
| Finland (`FI`) | `hetu` | `131052-308T` — date + mod-31 control character |
| Portugal (`PT`) | `nif` | `123456789` — mod-11 check digit |
| Belgium (`BE`) | `national_register_number` | `85073003328` — birth date + mod-97 |
| Sweden (`SE`) | `personnummer` | `850510-1009` — date + Luhn checksum |

`EU` as a region filter enables all ten country modules. There is deliberately
no single country-agnostic EU identifier recognizer.

## Privacy and data handling

- Detection runs entirely in-process/offline; the library makes no network
  calls, downloads no models and has no telemetry.
- `countMatches`/`count_matches` returns only class counts, strong counts and
  totals. Use it when the receiving system only needs aggregate metadata.
- `detect` and `redact` necessarily receive the input text and return spans or
  redacted text in the caller's process. The caller is responsible for not
  forwarding the original text, matched values (`text`/`canonical`) or
  redacted content outside its trust boundary unless that is intended.
- Recommended downstream pattern (Shadow AI Monitor): scan locally, send only
  `classes`, `strongClasses`, totals and byte/event metadata; never send
  prompts, OCR text, file contents or identifier values.

## Limitations

- **Heuristics are not identity proof.** Name and address detection are
  bounded, context-required heuristics (Latin and major Indic scripts for
  names; Latin-script address patterns). Lowercase/Hinglish names,
  single-word names, regional-script addresses, organisations and free-form
  variants need a trained NER adapter. Checksum-valid identifiers are not
  proof of issuance or ownership.
- **US driver's licences** cover a small set of state shapes and are
  heuristics; other states are not claimed. Passport and some tax/bank rules
  are structural only.
- **Singapore** `sg_passport` and `sg_bank_account` are format/context rules;
  only NRIC/FIN/UEN have checksums.
- **European coverage** is limited to deterministic, reliable country
  identifiers with meaningful checks; it is not a complete PII detector for
  each country (no general address/name or health-insurance coverage beyond
  the listed modules).
- **Cross-region ambiguity:** with all regions enabled, shapes can be claimed
  by higher-priority recognizers from another region. Use `regions`/`countries`
  filters to match your deployment. For example an all-region scan can claim a
  valid-looking 9-digit Portuguese NIF where an India-only scan would treat the
  same digits as an Indian bank candidate; SSN-shaped values are claimed by US
  `ssn` globally-eligible scopes.
- **Digit normalization** covers the shared supported scripts only; other
  Unicode decimal digits are not normalized. Offsets are code points in Python
  and UTF-16 code units in JavaScript.
- **No partial spans or fuzzy matching:** only complete regex matches are
  returned; matches never overlap.
- **IBAN** recognizes listed ISO 13616 country lengths and mod-97; invalid or
  unlisted countries are rejected.
- **Legacy artifacts are not automatically migrated.** `indian_pii/` and
  `js/indian-pii.js` retain old class IDs (`creditcard`) and old APIs. The
  Presidio adapter remains in the legacy package; a native adapter for
  `saferouter_pii` is not part of this refactor.

See [`docs/GAP_ANALYSIS.md`](docs/GAP_ANALYSIS.md) for the full coverage and
gap analysis and [`docs/PARITY.md`](docs/PARITY.md) for the language contract.

## Testing and development

```bash
# Python: new API tests, shared vectors, and legacy regression suites
python3 -m unittest discover -s tests -v
PYTHONPATH=python python3 -m unittest tests.test_api tests.test_shared_vectors -v

# JavaScript: shared vectors, API contract, region rules and classic bundle
node --test js/test.mjs js/noise.test.mjs js/api.test.mjs js/regions.test.mjs js/global-bundle.test.mjs
npm test

# Regenerate generated taxonomy/vectors/bundle after changing registry metadata/rules
npm run build
# (individually: npm run build:taxonomy, npm run build:vectors, npm run build:bundle)
```

The legacy evaluation and benchmark runners (`evaluation/`, `bench/`) still
exercise the preserved `indian_pii`/`js/indian-pii.js` baseline so the pinned
historical reports remain reproducible. The new package is verified against
the same India corpus behavior with explicit `regions: ['IN']` in
`shared/vectors.json` and the API tests. See [`docs/PARITY.md`](docs/PARITY.md)
for the contract and intentional differences, and
[`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) for adding a country recognizer.

## Publication

The repository was renamed from `saferouter/indian-pii-recognizers` to
[`saferouter/pii-recognizers`](https://github.com/saferouter/pii-recognizers);
GitHub redirects the old URLs, but downstream sync scripts, CI raw-URL checks
and links should use the new name.

Remaining publication tasks (require package registry access/actions):

1. Claim/publish the npm package `@saferouter/pii-recognizers` (the scope is
   owned by the maintainer; the name is not currently published).
2. Register/publish `saferouter-pii-recognizers` on PyPI (name not currently
   published). Ensure the legacy `indian_pii` compatibility strategy and
   deprecation policy are agreed before removing old files.
3. Update downstream repos that reference the old repository name/path (for
   example Shadow AI Monitor's sync workflow).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
