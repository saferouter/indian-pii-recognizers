# SafeRouter PII recognizers — independent accuracy evaluation

Corpus v1.0 · 87 documents · 78 hand-labelled entities · 26 classes · sha256 `80a7eda75c6921bab342ea09473837130abb8684efe983b9b19790b0361c8006`

Labels are authored from synthetic document scenarios with exact Unicode code-point spans; they are never generated from recognizer output. Offsets refer to the original text (including Unicode-digit and astral characters).

## Engine parity

- Equivalent detections/redaction/metrics: **yes** (87 documents, 78 predictions).
- Detection diffs: 0 · redaction diffs: 0 · metric diffs: 0.

## Engine: python

- Corpus version: 1.0 (sha256 `80a7eda75c6921ba…`)
- Documents: 87 · labels: 78 · characters: 3657 · classes: 26

### Overall strict exact-match metrics

| Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|
| 78 | 78 | 78 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |

- Macro-average across active classes: precision 1.000, recall 1.000, F1 1.000.
- Partial spans and class-mismatch overlaps are listed separately below and count as both a false positive and a false negative in strict metrics.

### Per entity class

| Class | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans |
|---|---|---|---|---|---|---|---|---|---|
| aadhaar | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| abha | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| abha_address | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| address | 5 | 5 | 5 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| bank | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| cin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| credit_card | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| din | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| dob | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| driving_licence | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| email | 8 | 8 | 8 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| gstin | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| iec | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| ifsc | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| landline | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| llpin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile | 6 | 6 | 6 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile91 | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| name | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| pan | 7 | 7 | 7 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| passport | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| pincode | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| tan | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| upi | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| utr | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| voter_id | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |

### Per corpus category

| Category | Docs | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear-positive | 26 | 28 | 28 | 28 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| context-dependent | 9 | 9 | 9 | 9 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| ambiguous | 8 | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| difficult-negative | 11 | 0 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0 | 0 |
| mixed-language-indian-script | 10 | 10 | 10 | 10 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| unicode-digits | 13 | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| overlap-adjacent | 10 | 16 | 16 | 16 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |

### Redaction

- Exact label-derived redaction: **87/87** documents (1.000).
- Surrounding text and offsets preserved relative to emitted spans: **87/87** documents (1.000).
- Offset/redaction reconstruction errors: **0**.
- No redaction mismatches.

### False positives

None.

### False negatives

None.

### Partial-span matches (same class, different span)

None.

### Class-mismatch overlaps

None.

## Engine: javascript

- Corpus version: 1.0 (sha256 `80a7eda75c6921ba…`)
- Documents: 87 · labels: 78 · characters: 3657 · classes: 26

### Overall strict exact-match metrics

| Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|
| 78 | 78 | 78 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |

- Macro-average across active classes: precision 1.000, recall 1.000, F1 1.000.
- Partial spans and class-mismatch overlaps are listed separately below and count as both a false positive and a false negative in strict metrics.

### Per entity class

| Class | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans |
|---|---|---|---|---|---|---|---|---|---|
| email | 8 | 8 | 8 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| pan | 7 | 7 | 7 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| aadhaar | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| credit_card | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| gstin | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| iec | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| abha_address | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| upi | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| landline | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile91 | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| mobile | 6 | 6 | 6 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| abha | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| ifsc | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| passport | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| voter_id | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| driving_licence | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| cin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| llpin | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| tan | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| din | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| dob | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| address | 5 | 5 | 5 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| pincode | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| name | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| utr | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |
| bank | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 |

### Per corpus category

| Category | Docs | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial | Class mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear-positive | 26 | 28 | 28 | 28 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| context-dependent | 9 | 9 | 9 | 9 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| ambiguous | 8 | 2 | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| difficult-negative | 11 | 0 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0 | 0 |
| mixed-language-indian-script | 10 | 10 | 10 | 10 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| unicode-digits | 13 | 13 | 13 | 13 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| overlap-adjacent | 10 | 16 | 16 | 16 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0 | 0 |

### Redaction

- Exact label-derived redaction: **87/87** documents (1.000).
- Surrounding text and offsets preserved relative to emitted spans: **87/87** documents (1.000).
- Offset/redaction reconstruction errors: **0**.
- No redaction mismatches.

### False positives

None.

### False negatives

None.

### Partial-span matches (same class, different span)

None.

### Class-mismatch overlaps

None.
