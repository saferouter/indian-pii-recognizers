# Precision/recall benchmark (1c-13)

A standalone deliverable, not part of the strength-semantics doc pass:
the detector's measured behavior on a labeled corpus, with the numbers
pinned in the unit suite so detector changes cannot silently move them.

```
python3 bench/run.py           # markdown report on stdout
python3 bench/run.py --json    # machine-readable
```

## What it measures

- **Negative corpus** (clean prose in English and Devanagari, JSON
  logs, CSV, deliberate confusables): every detection is a false
  positive, split by **strength** — `strong` and `weak` FPs are
  different risk classes, because a governance policy acting only on
  strong matches sees a different rate than one acting on everything.
  Normalized to **FPs per 10,000 characters** so categories of
  different sizes compare.
- **Positive corpus** (labeled identifiers embedded in realistic
  prose, English and Devanagari): recall per class and precision.
  Recall is designed to be 1.0 — a miss is a detector regression, and
  the runner exits non-zero on one.
- **Cross-language parity**: the same corpus through the JS port must
  give Python-identical per-doc counts and full ordered detections —
  spans, matched text, strength, validation status, taxonomy, canonical
  values, placeholders and redacted output, with JS UTF-16 offsets
  converted to Python code points. Zero diffs is the norm; the
  runner exits non-zero on a diff.

Current headline (pinned in `tests/test_benchmark.py`):
**0 strong + 0 weak FPs** on the negative corpus (0.0 FPs / 10k chars),
recall **1.0** and **positive-corpus precision 1.0** on the labeled corpus,
**0** JS/Python diffs. An earlier baseline had 13 weak FPs
(76.56 FPs / 10k chars) on the same corpus.

Read the four numbers as what they are (2026-12-20 review, P2-5):

- **Positive-corpus precision** — of what the detector flags on the
  labeled corpus, how much is a labeled identifier. Not real-world
  precision: this corpus contains only realistic prose around real
  identifiers, and none of the clean prose a production stream mixes
  in. That dilutes precision relative to the field.
- **Negative-corpus FPs per 10k chars** — how noisy the detector is on
  clean text, split by strength (a policy acting only on strong matches
  sees the strong rate, one acting on everything sees the weak rate).
- **Recall on the labeled corpus** — designed to be 1.0; a miss is a
  detector regression and the runner exits non-zero on one.
- **Real-world precision: not yet measured.** The corpora are
  synthetic; no field-accuracy claim can be made from this benchmark.

The earlier weak FPs came from shape-identical numeric runs: 13-digit
epoch-millisecond timestamps, 10-digit order/tracking ids, lowercase IFSC
lookalikes, invalid checksum shapes falling through to bank, and an
example PAN. The detector now rejects those candidates when an explicit
non-PII label precedes them (or when invalid checksum/example wording applies)
while keeping bare ambiguous shapes weak and retaining all labeled true
positives. Keyword-less shapes elsewhere in arbitrary text are still
reported weak by design, so a policy acting only on strong matches remains
the low-false-positive option.

## What it is NOT

- Not a real-world labeled corpus. The text is synthetic by
  construction; the numbers are honest about *this* corpus and no
  further. Do not quote them as product accuracy claims.
- Not a benchmark of the extension's vendored copy — the extension
  vendors the generated classic bundle from this package, which is
  byte-identical to the ESM entry point it is built from.

## Using it for design changes

The corpus is small enough to reason about and deterministic (no RNG,
no seed). To quantify a proposed change — bounding the bank pattern at
18 digits, adding a keyword, tightening the mobile shape — edit
nothing: run the benchmark before and after the change and read the
per-category table. The confusable category exists precisely to show
which near-misses a change would absorb or create.
