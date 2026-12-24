# Indian PII Recognizers — independent accuracy evaluation

Corpus v1.0 · 87 documents · 78 hand-labelled entities · 26 classes · sha256 `73f1993d13cbd3d9b45eb43d816352f730d10c43dde687aaff711fc8044bc408`

Labels are authored from synthetic document scenarios with exact Unicode code-point spans; they are never generated from recognizer output. Offsets refer to the original text (including Unicode-digit and astral characters).

## Engine parity

- Equivalent detections/redaction/metrics: **yes** (87 documents, 87 predictions).
- Detection diffs: 0 · redaction diffs: 0 · metric diffs: 0.

## Engine: python

- Corpus version: 1.0 (sha256 `73f1993d13cbd3d9…`)
- Documents: 87 · labels: 78 · characters: 3657 · classes: 26

### Overall strict exact-match metrics

| Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|
| 78 | 87 | 75 | 12 | 3 | 0.862 | 0.962 | 0.909 | 2 | 0 |

- Macro-average across active classes: precision 0.893, recall 0.967, F1 0.914.
- Partial spans and class-mismatch overlaps are listed separately below and count as both a false positive and a false negative in strict metrics.

### Per entity class

| Class | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans |
|---|---|---|---|---|---|---|---|---|---|
| email | 8 | 8 | 8 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| creditcard | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| aadhaar | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| gstin | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| iec | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| pan | 7 | 8 | 7 | 1 | 0 | 0.875 | 1.000 | 0.933 | 0 |
| abha_address | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| upi | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| landline | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile91 | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile | 6 | 8 | 6 | 2 | 0 | 0.750 | 1.000 | 0.857 | 0 |
| abha | 1 | 2 | 1 | 1 | 0 | 0.500 | 1.000 | 0.667 | 0 |
| ifsc | 1 | 2 | 1 | 1 | 0 | 0.500 | 1.000 | 0.667 | 0 |
| passport | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| voter_id | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| driving_licence | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| cin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| llpin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| tan | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| din | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| dob | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| address | 5 | 5 | 4 | 1 | 1 | 0.800 | 0.800 | 0.800 | 1 |
| pincode | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| name | 3 | 2 | 1 | 1 | 2 | 0.500 | 0.333 | 0.400 | 1 |
| utr | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| bank | 2 | 7 | 2 | 5 | 0 | 0.286 | 1.000 | 0.444 | 0 |

### Per corpus category

| Category | Docs | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear-positive | 26 | 28 | 28 | 28 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| context-dependent | 9 | 9 | 9 | 7 | 2 | 2 | 0.778 | 0.778 | 0.778 | 2 | 0 |
| ambiguous | 8 | 2 | 7 | 2 | 5 | 0 | 0.286 | 1.000 | 0.444 | 0 | 0 |
| difficult-negative | 11 | 0 | 5 | 0 | 5 | 0 | 0.000 | 0.000 | 0.000 | 0 | 0 |
| mixed-language-indian-script | 10 | 10 | 9 | 9 | 0 | 1 | 1.000 | 0.900 | 0.947 | 0 | 0 |
| unicode-digits | 13 | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| overlap-adjacent | 10 | 16 | 16 | 16 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |

### Redaction

- Exact label-derived redaction: **75/87** documents (0.862).
- Surrounding text and offsets preserved relative to emitted spans: **87/87** documents (1.000).
- Offset/redaction reconstruction errors: **0**.
- Documents with redaction mismatch: `ctx-name`, `ctx-address-with-period`, `amb-tracking-mobile`, `amb-order-bank`, `amb-batch-abha`, `amb-example-pan`, `amb-bare-mobile-negative`, `neg-log-timestamps`, `neg-bad-checksums`, `neg-bad-aadhaar`, `neg-lowercase-ifsc`, `mixed-hindi-name`

### False positives

| Doc | Category | Class | Span | Source text | Strength | Kind |
|---|---|---|---|---|---|---|
| ctx-name | context-dependent | name | 17:29 | `Priya Verma.` | strong | partial_span |
| ctx-address-with-period | context-dependent | address | 9:35 | `221B Baker Street, Mumbai.` | strong | partial_span |
| amb-tracking-mobile | ambiguous | mobile | 26:36 | `8642751309` | weak | spurious |
| amb-order-bank | ambiguous | bank | 9:21 | `123456789012` | weak | spurious |
| amb-batch-abha | ambiguous | abha | 17:37 | `12-3456-7890-1234-56` | weak | spurious |
| amb-example-pan | ambiguous | pan | 30:40 | `ABCDE1234F` | strong | spurious |
| amb-bare-mobile-negative | ambiguous | mobile | 10:20 | `9876501234` | weak | spurious |
| neg-log-timestamps | difficult-negative | bank | 7:20 | `1700000000123` | weak | spurious |
| neg-log-timestamps | difficult-negative | bank | 67:80 | `1700000060451` | weak | spurious |
| neg-bad-checksums | difficult-negative | bank | 47:66 | `4111 1111 1111 1112` | weak | spurious |
| neg-bad-aadhaar | difficult-negative | bank | 33:47 | `2345 6789 0125` | weak | spurious |
| neg-lowercase-ifsc | difficult-negative | ifsc | 8:19 | `item0000001` | weak | spurious |

### False negatives

| Doc | Category | Class | Span | Surface | Kind | Note |
|---|---|---|---|---|---|---|
| ctx-name | context-dependent | name | 17:28 | `Priya Verma` | partial_span | — |
| ctx-address-with-period | context-dependent | address | 9:34 | `221B Baker Street, Mumbai` | partial_span | — |
| mixed-hindi-name | mixed-language-indian-script | name | 5:16 | `राहुल शर्मा` | missed | Devanagari personal name; regional-script names are a known heuristic limitation. |

### Partial-span matches (same class, different span)

| Doc | Class | Expected span | Predicted span | Overlap | Expected text | Predicted text |
|---|---|---|---|---|---|---|
| ctx-name | name | 17:28 | 17:29 | 11 | `Priya Verma` | `Priya Verma.` |
| ctx-address-with-period | address | 9:34 | 9:35 | 25 | `221B Baker Street, Mumbai` | `221B Baker Street, Mumbai.` |

### Class-mismatch overlaps

None.

## Engine: javascript

- Corpus version: 1.0 (sha256 `73f1993d13cbd3d9…`)
- Documents: 87 · labels: 78 · characters: 3657 · classes: 26

### Overall strict exact-match metrics

| Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|
| 78 | 87 | 75 | 12 | 3 | 0.862 | 0.962 | 0.909 | 2 | 0 |

- Macro-average across active classes: precision 0.893, recall 0.967, F1 0.914.
- Partial spans and class-mismatch overlaps are listed separately below and count as both a false positive and a false negative in strict metrics.

### Per entity class

| Class | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans |
|---|---|---|---|---|---|---|---|---|---|
| email | 8 | 8 | 8 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| creditcard | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| aadhaar | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| gstin | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| iec | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| pan | 7 | 8 | 7 | 1 | 0 | 0.875 | 1.000 | 0.933 | 0 |
| abha_address | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| upi | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| landline | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile91 | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile | 6 | 8 | 6 | 2 | 0 | 0.750 | 1.000 | 0.857 | 0 |
| abha | 1 | 2 | 1 | 1 | 0 | 0.500 | 1.000 | 0.667 | 0 |
| ifsc | 1 | 2 | 1 | 1 | 0 | 0.500 | 1.000 | 0.667 | 0 |
| passport | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| voter_id | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| driving_licence | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| cin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| llpin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| tan | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| din | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| dob | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| address | 5 | 5 | 4 | 1 | 1 | 0.800 | 0.800 | 0.800 | 1 |
| pincode | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| name | 3 | 2 | 1 | 1 | 2 | 0.500 | 0.333 | 0.400 | 1 |
| utr | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| bank | 2 | 7 | 2 | 5 | 0 | 0.286 | 1.000 | 0.444 | 0 |

### Per corpus category

| Category | Docs | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear-positive | 26 | 28 | 28 | 28 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| context-dependent | 9 | 9 | 9 | 7 | 2 | 2 | 0.778 | 0.778 | 0.778 | 2 | 0 |
| ambiguous | 8 | 2 | 7 | 2 | 5 | 0 | 0.286 | 1.000 | 0.444 | 0 | 0 |
| difficult-negative | 11 | 0 | 5 | 0 | 5 | 0 | 0.000 | 0.000 | 0.000 | 0 | 0 |
| mixed-language-indian-script | 10 | 10 | 9 | 9 | 0 | 1 | 1.000 | 0.900 | 0.947 | 0 | 0 |
| unicode-digits | 13 | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| overlap-adjacent | 10 | 16 | 16 | 16 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |

### Redaction

- Exact label-derived redaction: **75/87** documents (0.862).
- Surrounding text and offsets preserved relative to emitted spans: **87/87** documents (1.000).
- Offset/redaction reconstruction errors: **0**.
- Documents with redaction mismatch: `ctx-name`, `ctx-address-with-period`, `amb-tracking-mobile`, `amb-order-bank`, `amb-batch-abha`, `amb-example-pan`, `amb-bare-mobile-negative`, `neg-log-timestamps`, `neg-bad-checksums`, `neg-bad-aadhaar`, `neg-lowercase-ifsc`, `mixed-hindi-name`

### False positives

| Doc | Category | Class | Span | Source text | Strength | Kind |
|---|---|---|---|---|---|---|
| ctx-name | context-dependent | name | 17:29 | `Priya Verma.` | strong | partial_span |
| ctx-address-with-period | context-dependent | address | 9:35 | `221B Baker Street, Mumbai.` | strong | partial_span |
| amb-tracking-mobile | ambiguous | mobile | 26:36 | `8642751309` | weak | spurious |
| amb-order-bank | ambiguous | bank | 9:21 | `123456789012` | weak | spurious |
| amb-batch-abha | ambiguous | abha | 17:37 | `12-3456-7890-1234-56` | weak | spurious |
| amb-example-pan | ambiguous | pan | 30:40 | `ABCDE1234F` | strong | spurious |
| amb-bare-mobile-negative | ambiguous | mobile | 10:20 | `9876501234` | weak | spurious |
| neg-log-timestamps | difficult-negative | bank | 7:20 | `1700000000123` | weak | spurious |
| neg-log-timestamps | difficult-negative | bank | 67:80 | `1700000060451` | weak | spurious |
| neg-bad-checksums | difficult-negative | bank | 47:66 | `4111 1111 1111 1112` | weak | spurious |
| neg-bad-aadhaar | difficult-negative | bank | 33:47 | `2345 6789 0125` | weak | spurious |
| neg-lowercase-ifsc | difficult-negative | ifsc | 8:19 | `item0000001` | weak | spurious |

### False negatives

| Doc | Category | Class | Span | Surface | Kind | Note |
|---|---|---|---|---|---|---|
| ctx-name | context-dependent | name | 17:28 | `Priya Verma` | partial_span | — |
| ctx-address-with-period | context-dependent | address | 9:34 | `221B Baker Street, Mumbai` | partial_span | — |
| mixed-hindi-name | mixed-language-indian-script | name | 5:16 | `राहुल शर्मा` | missed | Devanagari personal name; regional-script names are a known heuristic limitation. |

### Partial-span matches (same class, different span)

| Doc | Class | Expected span | Predicted span | Overlap | Expected text | Predicted text |
|---|---|---|---|---|---|---|
| ctx-name | name | 17:28 | 17:29 | 11 | `Priya Verma` | `Priya Verma.` |
| ctx-address-with-period | address | 9:34 | 9:35 | 25 | `221B Baker Street, Mumbai` | `221B Baker Street, Mumbai.` |

### Class-mismatch overlaps

None.
