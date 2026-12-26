# Coverage and gap analysis

This is the current coverage and limitation record for
`@saferouter/pii-recognizers` / `saferouter-pii-recognizers` (v0.4.0). It
replaces the pre-refactor audit; the legacy `indian_pii/` and
`js/indian-pii.js` artifacts remain only for compatibility and historical
evaluation.

## What is implemented

### Architecture

- Country-independent core: shared digit/whitespace normalization, ASCII
  boundary/folding rules, declarative recognizer registry and discovery,
  priority-ordered scanning, overlap claiming, context/negative-context
  validation, strength classification, canonicalization, redaction,
  placeholders and counting.
- Global recognizers: `email`, `credit_card` (Luhn, alias `creditcard`),
  `iban` (mod-97 and country lengths for 85 countries), `dob` (calendar
  validation, context-gated, ambiguity-preserving day/month ordering) and
  `phone` (E.164-style `+` shape, 7–15 digits).
- Regional modules: 23 preserved India recognizers (dates of birth moved to
  the global layer); 8 US recognizers; 6 Singapore recognizers; 11
  recognizers across 10 individual EU country
  modules (DE, FR, IT, ES, NL, PL, FI, PT, BE, SE).
- Unified filters (`regions`, `countries`, `classes`, `includeGlobal` /
  `include_global`), result contract, counts and redaction in both languages.
- Generated shared taxonomy (`shared/taxonomy.json`) and 202-vector synthetic
  parity corpus (`shared/vectors.json`), checked by Python and JavaScript.
- Committed offline classic bundle `js/pii-recognizers.global.js` built from
  `js/index.js`, exercised by `js/global-bundle.test.mjs`.

### Recognizer coverage and validation tier

| Region / module | Classes | Deterministic checksum / validation |
| --- | --- | --- |
| Global | `email`, `credit_card`, `iban`, `dob`, `phone` | `credit_card` Luhn; `iban` mod-97 + country length; `dob` calendar validation (leap years, month lengths) with DOB context; email/phone structural |
| India (23) | `aadhaar`, `gstin`, `iec`, `pan`, `abha_address`, `upi`, `landline`, `mobile91`, `mobile`, `abha`, `ifsc`, `passport`, `voter_id`, `driving_licence`, `cin`, `llpin`, `tan`, `din`, `address`, `pincode`, `name`, `utr`, `bank` | `aadhaar` Verhoeff; `gstin` mod-36; `pan` holder-character structure; other format/context rules; `name`/`address` heuristic |
| US (8) | `ssn`, `itin`, `ein`, `us_passport`, `us_drivers_license`, `us_routing_number`, `us_bank_account`, `us_phone` | `us_routing_number` ABA checksum/prefix; SSN/ITIN/EIN structural rules; phone NANP rules; passport/DL/bank structural/context |
| Singapore (6) | `nric`, `fin`, `uen`, `sg_phone`, `sg_passport`, `sg_bank_account` | `nric`/`fin`/`uen` checksums; phone prefix/context; passport/bank structural/context |
| EU per country (11) | DE `steuer_id`; FR `nir`; IT `codice_fiscale`; ES `dni`/`nie`; NL `bsn`; PL `pesel`; FI `hetu`; PT `nif`; BE `national_register_number`; SE `personnummer` | Checksums/date structure for each listed class (ISO 7064, mod-97, mod-23, 11-test, mod-31, mod-11, Luhn etc. as documented in README) |

`validated` is true for checksum-backed classes when the checksum passes and
for `dob` when calendar validation passes. Other structural matches remain
`validated: false`. A format or checksum match does not prove issuance,
ownership or that the value belongs to a real person.

## Deliberate non-goals and limitations

### Detection semantics

- **Names and addresses are bounded heuristics.** Indian `name` (capitalised
  Latin/Indic tokens) and `address` (Latin-script patterns) require context
  and do not cover lowercase/Hinglish names, single-word names, organisations,
  regional-script addresses or free-form variants. There is no bundled NER
  model; a trained adapter is optional and outside the core package.
- **No full national coverage claimed.** US `us_drivers_license` covers a
  small set of state shapes (CA/FL/IL/NY/TX/PA) heuristically; other states and
  many local identifiers are not covered. US/SG bank accounts and passports
  are structural/context rules, not live-registry verification.
- **Europe is per-country only.** There is no single EU-wide identifier
  recognizer and no general EU name/address/health coverage. Only the listed
  deterministic per-country classes are supported; `regions: ["EU"]` is the
  union of those country modules.
- **Global coverage is narrow.** `phone` recognizes `+`-prefixed international
  shapes; national phone numbers are handled by regional modules (`mobile91`,
  `us_phone`, `sg_phone`, etc.). `iban` recognizes only the 85 listed ISO
  country lengths; non-IBAN bank account formats exist only for India, US and
  Singapore.
- **No fuzzy/partial matching.** Only complete regex matches are returned and
  matches never overlap. Format variants not described by the rules are not
  guessed.
- **Digit normalization is deliberately bounded** to the supported script
  blocks listed in `docs/PARITY.md`; other Unicode decimal digits are not
  treated as ASCII. Context/cue folding is ASCII-only.
- **Heuristic/structural outliers remain possible.** Broad classes such as
  India `bank` are low priority and context/negative-context gated to limit
  noise, but all regex-based detectors can produce false positives on
  synthetic shapes; strength and context are triage signals, not a guarantee.
- **Cross-region ambiguity is intentional and filter-dependent.** With no
  region filter every country is enabled and priority chooses the class for
  overlapping shapes (for example US `ssn` over India `bank` on a hyphenated
  9-digit shape, or EU/India numeric overlaps). Deployments should pass
  explicit `regions`/`countries` filters.

### Interfaces and integrations

- **Offsets differ by language:** Python code-point offsets versus JavaScript
  UTF-16 code units. Both address the original input for their runtime; see
  `docs/PARITY.md`.
- **Legacy artifacts are not migrated:** `indian_pii/` and
  `js/indian-pii.js` keep old class IDs/APIs for historical evaluation,
  benchmark and downstream compatibility. They are deprecated, not part of the
  new contract.
- **Presidio is legacy-only:** no native Presidio adapter is included in
  `saferouter_pii`; the optional Presidio extra/tests exercise
  `indian_pii.presidio`. A future adapter can be built from the new registry
  metadata but is not claimed here.
- **Evaluation and benchmark corpora pin the legacy baseline:** they are
  preserved so historical numbers remain reproducible; expanding them to the
  53-recognizer new API is future work. New parity coverage comes from
  `shared/vectors.json` and region tests.
- **Downstream migration is documented, not applied in downstream repos:**
  Shadow AI Monitor/Collector changes (class `credit_card` migration, explicit
  region/country config and bundle sync) are described in
  `docs/DOWNSTREAM_INTEGRATION.md` for maintainers to apply in those
  repositories.

## Publication and repository tasks remaining

The GitHub repository has been renamed to
[`saferouter/pii-recognizers`](https://github.com/saferouter/pii-recognizers)
(old URLs redirect). Remaining tasks:

1. Publish `@saferouter/pii-recognizers` on npm (requires ownership/access to
   the `@saferouter` scope).
2. Register and publish `saferouter-pii-recognizers` on PyPI.
3. Agree a deprecation/removal policy for the legacy `indian_pii` and
   `js/indian-pii.js` artifacts and legacy-only Presidio adapter.
4. Apply the documented downstream sync-path/CI updates in consumer repos.
