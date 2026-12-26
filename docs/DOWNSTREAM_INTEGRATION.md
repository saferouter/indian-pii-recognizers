# Downstream integration guide

This guide covers consumers of the recognizer library, especially SafeRouter's
**Shadow AI Monitor** (browser extension) and **Shadow AI Collector**
(metadata store/dashboard). The packages are `@saferouter/pii-recognizers`
(JavaScript) and `saferouter-pii-recognizers` (Python). The repository is
`saferouter/pii-recognizers`; GitHub redirects the old
`indian-pii-recognizers` URLs.

There is one canonical recognizer API. The pre-refactor `indian_pii` package
and `js/indian-pii.js` bundle have been removed; downstream consumers vendor
the generated classic bundle (`js/pii-recognizers.global.js`) or import the
ESM entry point directly.

## Shadow AI Monitor

### Current coupling found by inspection

- `package.json` pins `@saferouter/pii-recognizers` to an exact git commit;
  `scripts/build.mjs` copies the installed dependency's
  `js/pii-recognizers.global.js` to `src/pii-recognizers.js` (a verbatim
  generated file). `manifest.json` loads `src/pii-recognizers.js` in the
  content-script list and `src/offscreen.html` loads it in the OCR host.
  **It does not use `js/indian-pii.js`.**
- `src/detection.js` adapts the bundle to the Monitor's count-oriented API:
  it defines `SR.DETECTION_CLASSES` (the India class list), `SR.CLASS_MAP`
  (`credit_card` → the Monitor's stable `creditcard` name) and
  `SR.scanPII(text)`, which calls `SR.detect(text, { classes:
  SR.DETECTION_CLASSES })` — the documented options-object form — and builds
  its own `counts`/`strongCounts`/`total`/`strongTotal` summary keyed by the
  Monitor's class names.
- Detector consumers (`src/content.js`, `src/files.js`, `src/ocr.js`,
  `src/ocr-host.js`) call `SR.scanPII(...)`; tests additionally exercise
  `SR.detect`, `SR.REGEX`, `SR.RECOGNIZERS[*].regex` (fresh regex clones) and
  `SR.CLASSES`. Result fields used are the documented contract
  (`item.class`, `item.strength`, `entity_type`).
- The legacy surfaces removed in the cleanup — the positional
  `detect(text, 'pan')` class filter, the `dataClass`/`entityType` result
  getters and the camelCase `countMatches` count keys — are **not used** by
  the Monitor.
- `src/policy.js` composes `defaultPolicy` with local/managed/remote sources
  using `perClass`, `perSite`, `actionFor`, `uploadDecision`,
  `uploadScanDecision` and strictest-wins administrative merge. There is no
  detection-scope configuration today; `scanPII` pins the India class list.

### Follow-up work for the Monitor

1. **Re-pin and re-vendor after this cleanup lands.** Bump the pinned
   `@saferouter/pii-recognizers` git commit in `package.json` and re-run
   `scripts/build.mjs` so `src/pii-recognizers.js` is regenerated. The bundle
   attaches the same `globalThis.SR` namespace with `detect`, `redact`,
   `countMatches`, `CLASSES`, `REGEX`, `RECOGNIZERS`, `PLACEHOLDERS`,
   `ENTITY_TYPES`, `ENTITY_CATEGORIES`, validators and `canonicalize`, so no
   Monitor code changes are required beyond re-vendoring.
2. **Make the detection scope configurable (optional improvement).** The
   Monitor currently pins the India class list via `SR.DETECTION_CLASSES`.
   If a wider scope is ever desired, pass an explicit options object per
   scan (for example `{ regions: ['IN'], includeGlobal: true }`); the same
   bundle supports all regions/countries via options, and unscoped calls see
   US/SG/EU rules claim shared shapes by priority.
3. **Keep the alias map.** `SR.CLASS_MAP` (`credit_card` → `creditcard`)
   stays correct: results and count keys from the package always use the
   canonical `credit_card` ID.
4. **Preserve privacy and offline behavior.** The classic bundle is
   dependency-free and offline: it contains no `fetch`, `XMLHttpRequest`,
   `WebSocket`, dynamic `import()`, `require()` runtime loading, timers or
   telemetry; `js/global-bundle.test.mjs` asserts this in an isolated `vm`
   context. Keep vendoring as a local build step, count on-device and
   transmit only metadata: `classes` (class → count), `strongClasses`
   (class → strong count) and totals/byte metadata. Never add prompt, paste,
   file, OCR or matched-value fields to events. The vendored Tesseract OCR
   assets and offscreen hosting stay unchanged and local.

## Shadow AI Collector

### Preserved event model

The collector's metadata-only contract is intentionally region-agnostic and
does not need a schema break for the recognizer refactor:

- Events carry `classes: { <class>: count }` and optional
  `strongClasses: { <class>: count }`, plus `totalIdentifiers` /
  `strongIdentifiers` and byte/event metadata. There is no content field.
- `validate.js` accepts lowercase class keys matching
  `^[a-z][a-z0-9_-]{0,63}$` (so both `credit_card` and legacy `creditcard`
  validate), caps keys at 64 and counts at 1,000,000, and requires
  `strongClasses` to be a subset of `classes` with counts no larger than the
  matching class count.
- `store.js` stores `classes`/`strong_classes` JSON, aggregates per class with
  SQLite `json_each`, and preserves legacy rows (`strong_classes IS NULL`) via
  its existing fallback. `ocsf.js` emits sorted class maps. No collector
  server/schema content change is required to accept the new keys.

Do **not** add prompt/OCR/match-value fields or per-event content, and do not
reject new class IDs or underscores. Continue to tolerate unknown future class
keys (aggregate as “unknown” where a label is needed) so a newer monitor can
report to an older collector.

### Taxonomy mapping for dashboard aggregation

To aggregate dashboards by Global / India / US / Singapore / EU country
without changing the event envelope, derive groups from the class key using
the generated `shared/taxonomy.json` mapping (ship a small table in the
collector or read the packaged taxonomy; update when recognizers change):

| Dashboard bucket | Canonical classes |
| --- | --- |
| Global | `email`, `credit_card`, `dob`, `iban`, `phone` |
| India (`IN`) | `aadhaar`, `gstin`, `iec`, `pan`, `abha_address`, `upi`, `landline`, `mobile91`, `mobile`, `abha`, `ifsc`, `passport`, `voter_id`, `driving_licence`, `cin`, `llpin`, `tan`, `din`, `address`, `pincode`, `name`, `utr`, `bank` |
| United States (`US`) | `ssn`, `itin`, `ein`, `us_passport`, `us_drivers_license`, `us_routing_number`, `us_bank_account`, `us_phone` |
| Singapore (`SG`) | `nric`, `fin`, `uen`, `sg_phone`, `sg_passport`, `sg_bank_account` |
| EU — Germany | `steuer_id` |
| EU — France | `nir` |
| EU — Italy | `codice_fiscale` |
| EU — Spain | `dni`, `nie` |
| EU — Netherlands | `bsn` |
| EU — Poland | `pesel` |
| EU — Finland | `hetu` |
| EU — Portugal | `nif` |
| EU — Belgium | `national_register_number` |
| EU — Sweden | `personnummer` |

Implementation guidance:

- **Alias normalization:** map legacy `creditcard` to `credit_card` in a
  shared query/aggregation helper (and in alert text if class labels are
  shown) so older monitor events roll into the same Global/financial bucket.
  If you also normalize on ingest for new rows, backfill/query-normalize old
  rows consistently so totals are never double-counted; raw rows remain
  metadata-only.
- **Region/country grouping:** add a read-side mapping helper used by
  `store.js` queries / `server.js` stats endpoints / `public/app.js` display
  (and OCSF labels if desired). Group Global separately, countries under EU
  with a per-country key, and optionally roll EU country totals into an EU
  aggregate computed from the same per-class counts. Unknown keys fall into an
  “Other/Unknown” bucket rather than being dropped.
- **Counts and strong counts:** apply the same alias/group mapping to
  `strongClasses` so per-bucket strong counts remain aligned. Keep totals
  derived from the raw class counts (never sum overlapping buckets twice).
- **Noise/alerts:** `alerts.js` currently builds top-class text from event
  class keys; adding a human label lookup is optional and should still escape
  output. Keep enrichment metadata-only.
- **Tests/docs:** add collector tests for underscores (`credit_card`),
  legacy `creditcard`, unknown keys, and dashboard bucket mapping (including
  EU country vs EU rollup). Update README/dashboard labels to show the new
  canonical names and alias policy. The existing schema max 64 keys leaves
  headroom over the 53 classes (though a single event normally sees only a few).

## Evaluation and benchmark consumers

`evaluation/` and `bench/` run against the canonical package and the
generated classic bundle; they no longer execute any removed implementation.
The pinned Phase 5 report at `evaluation/reports/report.*` is archived
reference data from before the legacy-interface cleanup (it uses the
pre-rename `creditcard` class id); the current pinned report
(`phase-5.1-report.*`) is regenerated from the canonical implementation.
Historical reports are not part of CI expectations beyond their preserved
summary checks.
