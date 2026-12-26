# Downstream integration guide

This guide covers consumers of the recognizer library, especially SafeRouter's
**Shadow AI Monitor** (browser extension) and **Shadow AI Collector**
(metadata store/dashboard). The new packages are `@saferouter/pii-recognizers`
(JavaScript) and `saferouter-pii-recognizers` (Python). The repository was
renamed from `saferouter/indian-pii-recognizers` to
`saferouter/pii-recognizers`; GitHub redirects old URLs, but downstream sync
paths and CI raw-URL checks should be updated to the new name. The old
`indian-pii-recognizers` repo path, `js/indian-pii.js`, and `indian_pii`
package remain as legacy compatibility artifacts only.

No downstream repository was modified as part of the library refactor; the
changes below are the concrete integration checklist.

## Shadow AI Monitor

### Current coupling found by inspection

- `scripts/sync-pii.mjs` copies `../indian-pii-recognizers/js/indian-pii.js`
  to `src/pii-classes.js` (and copies the sibling `noise-corpus.mjs` to
  `tests/fixtures/noise-corpus.mjs`). It is the only vendoring path.
- `manifest.template.json` / `manifest.json` load `src/pii-classes.js` in the
  content-script list before `registry.js`, `policy.js`, `events.js`,
  `files.js`, `ocr.js`, `content.js`. `src/offscreen.html` loads
  `src/pii-classes.js` in the OCR host. `src/background.js` imports the event/
  policy/reporter scripts but not the detector.
- Every detector call is a classic global call into `SR`:
  - `src/content.js` `handleText()` calls `SR.countMatches(scanned)` with no
    options (line ~374).
  - `src/files.js` calls `SR.countMatches(...)` inside image OCR, scanned PDF,
    joined/separated text extraction and upload scan paths (lines ~815, 854,
    910, 912, 939, 957).
  - `src/ocr-host.js` calls `SR.countMatches(t)` in its readiness/page
    policy check (line ~282).
  - `scripts/noise.mjs` requires `src/pii-classes.js` and calls
    `SR.countMatches`.
- Monitor tests and docs assume legacy class IDs: `counts.creditcard` in
  `tests/pii.test.mjs`, `creditcard` in `tests/noise.test.mjs`, `creditcard`
  in `docs/POLICY.md`, `docs/DEPLOYMENT.md`, `managed-schema.json` examples,
  and the static class hint list in `src/options.html`. Noise fixtures include
  the generated `tests/fixtures/noise-corpus.mjs`.
- `src/policy.js` composes `defaultPolicy` with local/managed/remote sources
  using `perClass`, `perSite`, `actionFor`, `uploadDecision`,
  `uploadScanDecision` and strictest-wins administrative merge. There is no
  concept of detection scope today.
- The `.github/workflows/test.yml` vendoring check fetches
  `raw.githubusercontent.com/.../indian-pii-recognizers/<old-commit>/js/indian-pii.js`
  and diffs it against `src/pii-classes.js`.

### Required changes

1. **Vendor the new classic bundle.**
   - Update `scripts/sync-pii.mjs` to copy
     `../pii-recognizers/js/pii-recognizers.global.js` (the new repo path)
     to `src/pii-classes.js`, and `../pii-recognizers/js/noise-corpus.mjs` to
     `tests/fixtures/noise-corpus.mjs`. Keep the manual override argument so a
     path can be passed for CI/local checks.
   - Alternatively, build the bundle during the monitor build from the new
     `js/index.js` with the pinned esbuild command (see the main README) and
     copy the result. Do not hand-edit `src/pii-classes.js`; it should be a
     verbatim generated file.
   - Keep the manifest content-script order and `offscreen.html` loading
     unchanged: the IIFE attaches the same `globalThis.SR` namespace and
     defines `detect`, `redact`, `countMatches`, `CLASSES`, `REGEX`,
     `RECOGNIZERS`, `PLACEHOLDERS`, `ENTITY_TYPES`, `ENTITY_CATEGORIES`,
     validators, `canonicalize`, etc. Monitor scripts that load after it
     (`registry.js`, `policy.js`, `events.js`, `files.js`, `ocr.js`,
     `content.js`) continue to add their own properties to `SR`.
   - Update the CI vendoring step to fetch/diff the new generated
     `js/pii-recognizers.global.js` at the chosen upstream commit (or check
     sync output is byte-identical). Update the README tree/CONTRIBUTING/
     NOTICE references and remove the old `indian-pii.js` attribution.

2. **Make region/country scope configurable and pass it to every scan.**
   The new API defaults to all 53 recognizers when no filter is supplied.
   Calling `SR.countMatches(text)` with no options is therefore a behavior
   change (US/SG/EU rules become active and can claim Indian shapes by
   priority). Choose an explicit default and route it through all scans:
   - Add a detection-scope policy field, for example:
     ```json
     "detection": {
       "regions": ["IN"],
       "countries": [],
       "includeGlobal": true
     }
     ```
     Keep `["IN"]` as the legacy-compatible default (all regions/countries
     should require an explicit configuration). Validate/canonicalize values
     in `policy.js` against the new known sets (`GLOBAL`, `IN`, `US`, `SG`,
     `EU`; countries `IN`, `US`, `SG`, `BE`, `DE`, `ES`, `FI`, `FR`, `IT`,
     `NL`, `PL`, `PT`, `SE`) and keep managed/remote policy authority rules
     strictest-wins for scope or at minimum treat administrative scope as
     authoritative. Add the field to `redact`/options docs and the options UI.
   - Create one helper, for example
     `function scanOptions(policy) { return { regions: ..., countries: ..., includeGlobal: ... }; }`
     and use it for every detector call:
     - `src/content.js` `handleText()`: `SR.countMatches(scanned, scanOptions(policy))`.
     - `src/files.js`: pass the options into `SR.scanFiles(files, { ..., options })`
       (or a `countText(text)` closure) so all six `SR.countMatches` call sites
       receive the same options. Do not rely on the default inside `files.js`.
     - `src/ocr-host.js`: include the scan options in the OCR host's
       ping/policy/config exchange (or expose them on the `SR` config it
       reads) and pass them to its `SR.countMatches(t, options)` readiness
       check. Ensure `ocr.js`/offscreen messaging carries only options and
       recognized text stays local to the existing call path.
     - `scripts/noise.mjs` and tests: pass explicit options (for example
       `{ regions: ['IN'] }`) so noise reports remain reproducible.
   - If multiple policy scopes are desired per site, compose/validate them in
     the same policy layer; do not fork a separate extension build. The same
     bundle supports all regions/countries via options.

3. **Migrate class IDs and policy inputs.**
   - Canonical results/counts now use `credit_card` (the legacy `creditcard`
     token is still accepted as an alias on filter/class input and in
     `SR.canonicalize`, but never appears as a result/count key).
   - Update monitor tests (`tests/pii.test.mjs`, `tests/noise.test.mjs`,
     content/files/ocr tests) and docs/options hint lists from `creditcard` to
     `credit_card`; include the new 53-class list grouped by Global/India/US/
     Singapore/EU (or generate docs from `shared/taxonomy.json`).
   - In `policy.js`, normalize `perClass` keys through an alias map
     (`creditcard` → `credit_card`) when reading/administering policy so old
     administrator overrides keep matching new count keys. Keep policy action
     semantics unchanged.
   - Update `docs/POLICY.md`, `docs/DEPLOYMENT.md`, `managed-schema.json`
     examples and managed deployment templates. If existing collector events
     must keep old tokens, coordinate with the collector alias mapping below;
     do not silently mix both keys for the same class in new events.

4. **Preserve privacy and offline behavior.**
   - The new bundle is dependency-free and offline: it contains no `fetch`,
     `XMLHttpRequest`, `WebSocket`, dynamic `import()`, `require()` runtime
     loading, timers or telemetry; `js/global-bundle.test.mjs` asserts this in
     an isolated `vm` context. Keep vendoring as a local build/sync step.
   - Monitor must continue to count on-device and transmit only metadata:
     `classes` (class → count), `strongClasses` (class → strong count) and
     totals/byte metadata. Never add prompt, paste, file, OCR or matched-value
     fields to events. The existing event envelope has deliberately no field
     for content; keep it that way.
   - The vendored Tesseract OCR assets and offscreen hosting stay unchanged
     and local; adding scan options must not send OCR text off-device. Keep
     the existing “discard after counting” path and update
     `docs/PRIVACY.md` only to state the configured detection scope.

5. **Update tests and wiring checks.**
   - Update `tests/wiring.test.mjs`, `tests/contract.test.mjs`,
     `tests/pii.test.mjs`, `tests/noise.test.mjs`, `tests/files.test.mjs`,
     `tests/content.test.mjs` and `tests/ocr-host.test.mjs` for the bundle
     path/namespace, `credit_card`, and options passing.
   - Add a policy/options test proving regions/countries are configurable
     without a separate build and that changing the scope changes detection
     (for example an India-only default does not emit `us_ssn`, while an
     explicitly configured `US`/all scope does).
   - Update the CI vendoring/refresh check and changelog/version notes.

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

## Evaluation, benchmark and Presidio consumers

The legacy `indian_pii` package and `js/indian-pii.js` remain untouched and
continue to pass their preserved tests, `evaluation/` and `bench/` runners.
Those runners intentionally pin the historical baseline; they are not migrated
to the new 53-class API in this refactor. Consumers needing historical numbers
should keep using the legacy command paths; new deployments should import the
new packages and pass explicit filters. The optional Presidio adapter remains
in `indian_pii.presidio`; there is no new-package Presidio adapter yet.
