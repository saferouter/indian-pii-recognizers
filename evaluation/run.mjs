#!/usr/bin/env node
// Independent JavaScript evaluation runner for the unified recognizers.
//
// Reads the hand-labelled corpus in evaluation/corpus.json, evaluates the
// generated classic bundle (js/pii-recognizers.global.js, the browser
// distribution built from the canonical ESM entry point), and emits the
// same report schema as evaluation/run.py. Corpus label offsets are
// Unicode code-point offsets; JS UTF-16 match offsets are converted
// before scoring.
//
// Usage:
//   node evaluation/run.mjs
//   node evaluation/run.mjs --json
//   node evaluation/run.mjs --corpus evaluation/corpus.json
//   node evaluation/run.mjs --output-dir /tmp/evaluation-report

import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
require(path.join(ROOT, 'js', 'pii-recognizers.global.js'));
const SR = globalThis.SR;

const CORPUS_PATH = path.join(path.dirname(fileURLToPath(import.meta.url)), 'corpus.json');
const SCHEMA_VERSION = 1;

// --- Corpus loading and validation ---------------------------------------

function compareStrings(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

function validateCorpus(corpus) {
  if (!corpus || typeof corpus !== 'object' || Array.isArray(corpus)) {
    throw new Error('corpus must be a JSON object');
  }
  const documents = corpus.documents;
  if (!Array.isArray(documents) || documents.length === 0) {
    throw new Error('corpus must contain a non-empty documents list');
  }
  const seenIds = new Set();
  for (const doc of documents) {
    if (!doc || typeof doc !== 'object' || Array.isArray(doc)) {
      throw new Error('each corpus document must be an object');
    }
    const docId = doc.id;
    if (typeof docId !== 'string' || docId.length === 0) {
      throw new Error(`invalid document id: ${JSON.stringify(docId)}`);
    }
    if (seenIds.has(docId)) throw new Error(`duplicate document id: ${docId}`);
    seenIds.add(docId);
    if (typeof doc.category !== 'string' || doc.category.length === 0) {
      throw new Error(`${docId}: missing category`);
    }
    if (typeof doc.text !== 'string') throw new Error(`${docId}: text must be a string`);
    if (!Array.isArray(doc.labels)) throw new Error(`${docId}: labels must be a list`);
    const chars = Array.from(doc.text);
    let previousEnd = 0;
    const seenLabels = new Set();
    for (const label of doc.labels) {
      if (!label || typeof label !== 'object' || Array.isArray(label)) {
        throw new Error(`${docId}: each label must be an object`);
      }
      if (!SR.CLASSES.includes(label.class)) {
        throw new Error(`${docId}: unknown label class ${JSON.stringify(label.class)}`);
      }
      if (!Number.isInteger(label.start) || !Number.isInteger(label.end)) {
        throw new Error(`${docId}: label offsets must be integers`);
      }
      if (!(0 <= label.start && label.start < label.end && label.end <= chars.length)) {
        throw new Error(
          `${docId}: invalid span (${label.start}, ${label.end}) for ${label.class} ` +
          `in text of length ${chars.length}`
        );
      }
      if (label.start < previousEnd) {
        throw new Error(`${docId}: labels must be sorted and non-overlapping`);
      }
      previousEnd = label.end;
      if (label.surface !== undefined && label.surface !== null) {
        const actual = chars.slice(label.start, label.end).join('');
        if (typeof label.surface !== 'string' || actual !== label.surface) {
          throw new Error(
            `${docId}: label surface ${JSON.stringify(label.surface)} does not match ` +
            `text[${label.start}:${label.end}]=${JSON.stringify(actual)}`
          );
        }
      }
      const key = `${label.class}\u0000${label.start}\u0000${label.end}`;
      if (seenLabels.has(key)) throw new Error(`${docId}: duplicate label ${JSON.stringify([label.class, label.start, label.end])}`);
      seenLabels.add(key);
    }
  }
  if (corpus.offset_unit !== undefined && corpus.offset_unit !== null && corpus.offset_unit !== 'unicode-code-points') {
    throw new Error("corpus offset_unit must be 'unicode-code-points'");
  }
}

function loadCorpus(corpusPath) {
  const raw = fs.readFileSync(corpusPath);
  const corpus = JSON.parse(raw.toString('utf8'));
  validateCorpus(corpus);
  const sha256 = createHash('sha256').update(raw).digest('hex');
  return { corpus, sha256 };
}

// --- Offsets and detection -----------------------------------------------

// Convert a JavaScript UTF-16 code-unit offset into a Unicode code-point
// offset. Detection spans are always on code-point boundaries.
function utf16ToCodePointIndex(text, offset) {
  if (!Number.isInteger(offset) || offset < 0) {
    throw new Error(`invalid UTF-16 offset: ${JSON.stringify(offset)}`);
  }
  let units = 0;
  let codePoints = 0;
  for (const char of text) {
    if (units === offset) return codePoints;
    units += char.length; // 2 for an astral code point (surrogate pair)
    codePoints += 1;
    if (units > offset) throw new Error(`UTF-16 offset ${offset} splits a surrogate pair`);
  }
  if (units === offset) return codePoints;
  throw new Error(`UTF-16 offset ${offset} exceeds text length ${units}`);
}

function jsPredictions(text) {
  const chars = Array.from(text);
  const out = SR.detect(text).map((match) => {
    const start = utf16ToCodePointIndex(text, match.start);
    const end = utf16ToCodePointIndex(text, match.end);
    return {
      class: match.class,
      entity_type: match.entity_type,
      category: match.category,
      start,
      end,
      source_text: chars.slice(start, end).join(''),
      matched_text: match.text,
      strength: match.strength,
      validated: Boolean(match.validated),
      canonical: SR.canonicalize(match.class, match.text),
    };
  });
  out.sort((a, b) => (
    a.start - b.start || a.end - b.end || compareStrings(a.class, b.class)
  ));
  return out;
}

// --- Matching and metrics ------------------------------------------------

function ratio(numerator, denominator) {
  if (!denominator) return 0.0;
  return Math.round(numerator / denominator * 1e6) / 1e6;
}

function metricCounts(tp, fp, fn) {
  const precision = ratio(tp, tp + fp);
  const recall = ratio(tp, tp + fn);
  const f1 = precision + recall === 0
    ? 0.0
    : Math.round(2 * precision * recall / (precision + recall) * 1e6) / 1e6;
  return { precision, recall, f1 };
}

function overlapChars(aStart, aEnd, bStart, bEnd) {
  return Math.max(0, Math.min(aEnd, bEnd) - Math.max(aStart, bStart));
}

function labelRef(label) {
  const out = {
    class: label.class,
    start: label.start,
    end: label.end,
    surface: label.surface !== undefined ? label.surface : null,
  };
  if (Object.prototype.hasOwnProperty.call(label, 'note')) out.note = label.note;
  return out;
}

function predictionRef(pred) {
  return {
    class: pred.class,
    start: pred.start,
    end: pred.end,
    source_text: pred.source_text !== undefined ? pred.source_text : null,
  };
}

function matchPredictions(inputLabels, inputPredictions) {
  const labels = inputLabels.slice().sort((a, b) => (
    a.start - b.start || a.end - b.end || compareStrings(a.class, b.class)
  ));
  const predictions = inputPredictions.slice().sort((a, b) => (
    a.start - b.start || a.end - b.end || compareStrings(a.class, b.class)
  ));

  const buckets = new Map();
  labels.forEach((label, index) => {
    const key = `${label.class}\u0000${label.start}\u0000${label.end}`;
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push(index);
  });

  const matchedLabelIndices = new Set();
  const unmatchedPredictions = [];
  for (const pred of predictions) {
    const key = `${pred.class}\u0000${pred.start}\u0000${pred.end}`;
    const bucket = buckets.get(key);
    if (bucket && bucket.length) {
      matchedLabelIndices.add(bucket.shift());
    } else {
      unmatchedPredictions.push(pred);
    }
  }

  const unmatchedLabelIndices = [];
  labels.forEach((_, index) => {
    if (!matchedLabelIndices.has(index)) unmatchedLabelIndices.push(index);
  });
  const usedLabelIndices = new Set();
  const fpKind = new Map();
  const fpPair = new Map();
  const partialMatches = [];
  const classMismatches = [];

  unmatchedPredictions.forEach((pred, predIndex) => {
    const candidates = [];
    for (const labelIndex of unmatchedLabelIndices) {
      if (usedLabelIndices.has(labelIndex)) continue;
      const label = labels[labelIndex];
      const overlap = overlapChars(label.start, label.end, pred.start, pred.end);
      if (overlap <= 0) continue;
      const sameClass = label.class === pred.class;
      candidates.push({
        overlap,
        classRank: sameClass ? 0 : 1,
        start: label.start,
        end: label.end,
        cls: label.class,
        labelIndex,
      });
    }
    if (!candidates.length) {
      fpKind.set(predIndex, 'spurious');
      fpPair.set(predIndex, null);
      return;
    }
    candidates.sort((a, b) => (
      b.overlap - a.overlap ||
      a.classRank - b.classRank ||
      a.start - b.start ||
      a.end - b.end ||
      compareStrings(a.cls, b.cls) ||
      a.labelIndex - b.labelIndex
    ));
    const chosen = candidates[0];
    const label = labels[chosen.labelIndex];
    usedLabelIndices.add(chosen.labelIndex);
    fpPair.set(predIndex, chosen.labelIndex);
    const overlap = overlapChars(label.start, label.end, pred.start, pred.end);
    const entry = {
      class: pred.class,
      expected: labelRef(label),
      predicted: predictionRef(pred),
      overlap_chars: overlap,
      overlap_ratio_expected: ratio(overlap, label.end - label.start),
      overlap_ratio_predicted: ratio(overlap, pred.end - pred.start),
    };
    if (label.class === pred.class) {
      fpKind.set(predIndex, 'partial_span');
      partialMatches.push(entry);
    } else {
      fpKind.set(predIndex, 'class_mismatch');
      entry.exact_span = label.start === pred.start && label.end === pred.end;
      classMismatches.push(entry);
    }
  });

  const falsePositives = [];
  unmatchedPredictions.forEach((pred, predIndex) => {
    const labelIndex = fpPair.get(predIndex);
    falsePositives.push({
      ...pred,
      kind: fpKind.get(predIndex),
      overlaps_label: labelIndex === null || labelIndex === undefined
        ? null
        : labelRef(labels[labelIndex]),
    });
  });

  const pairedLabelKind = new Map();
  const pairedLabelPred = new Map();
  for (const [predIndex, labelIndex] of fpPair.entries()) {
    if (labelIndex === null || labelIndex === undefined) continue;
    pairedLabelKind.set(labelIndex, fpKind.get(predIndex));
    pairedLabelPred.set(labelIndex, unmatchedPredictions[predIndex]);
  }

  const falseNegatives = [];
  for (const labelIndex of unmatchedLabelIndices) {
    const pairedPred = pairedLabelPred.get(labelIndex);
    falseNegatives.push({
      ...labels[labelIndex],
      kind: pairedLabelKind.has(labelIndex) ? pairedLabelKind.get(labelIndex) : 'missed',
      overlaps_prediction: pairedPred === undefined ? null : predictionRef(pairedPred),
    });
  }

  return {
    tp: matchedLabelIndices.size,
    false_positives: falsePositives,
    false_negatives: falseNegatives,
    partial_matches: partialMatches,
    class_mismatches: classMismatches,
  };
}

// --- Redaction evaluation ------------------------------------------------

function expectedRedaction(chars, labels) {
  let out = '';
  let last = 0;
  const sorted = labels.slice().sort((a, b) => a.start - b.start || a.end - b.end);
  for (const label of sorted) {
    out += chars.slice(last, label.start).join('');
    out += SR.PLACEHOLDERS[label.class] || '<masked>';
    last = label.end;
  }
  out += chars.slice(last).join('');
  return out;
}

function reconstructRedaction(text, predictions) {
  const chars = Array.from(text);
  let out = '';
  let last = 0;
  const errors = [];
  const sorted = predictions.slice().sort((a, b) => a.start - b.start || a.end - b.end);
  for (const pred of sorted) {
    const start = pred.start;
    const end = pred.end;
    if (!Number.isInteger(start) || !Number.isInteger(end) || !(0 <= start && start < end && end <= chars.length)) {
      errors.push(`invalid span (${start}, ${end}) for ${pred.class}`);
      continue;
    }
    if (start < last) {
      errors.push(`overlapping span (${start}, ${end}) for ${pred.class}`);
      continue;
    }
    out += chars.slice(last, start).join('');
    out += SR.PLACEHOLDERS[pred.class] || '<masked>';
    last = end;
  }
  out += chars.slice(last).join('');
  return { reconstructed: out, errors };
}

// --- Report aggregation --------------------------------------------------

function emptyCounts() {
  return {
    documents: 0,
    expected: 0,
    predicted: 0,
    tp: 0,
    fp: 0,
    fn: 0,
    partial_spans: 0,
    class_mismatches: 0,
  };
}

function addCounts(target, docResult) {
  target.documents += 1;
  target.expected += docResult.labels.length;
  target.predicted += docResult.predictions.length;
  target.tp += docResult.tp;
  target.fp += docResult.fp;
  target.fn += docResult.fn;
  target.partial_spans += docResult.partial_matches.length;
  target.class_mismatches += docResult.class_mismatches.length;
}

function finishCounts(counts) {
  return { ...counts, ...metricCounts(counts.tp, counts.fp, counts.fn) };
}

function scoreDocument(doc, predictions, actualRedacted) {
  const text = doc.text;
  const chars = Array.from(text);
  const labels = doc.labels;
  const matched = matchPredictions(labels, predictions);
  const expected = expectedRedaction(chars, labels);
  const { reconstructed, errors } = reconstructRedaction(text, predictions);
  const redactionExact = actualRedacted === expected;
  const surroundingPreserved = errors.length === 0 && actualRedacted === reconstructed;

  const addDocContext = (items) => items.map((item) => ({
    ...item,
    doc_id: doc.id,
    doc_category: doc.category,
  }));

  return {
    id: doc.id,
    category: doc.category,
    tags: Array.isArray(doc.tags) ? doc.tags.slice() : [],
    note: doc.note !== undefined ? doc.note : null,
    text,
    labels,
    predictions,
    tp: matched.tp,
    fp: matched.false_positives.length,
    fn: matched.false_negatives.length,
    false_positives: addDocContext(matched.false_positives),
    false_negatives: addDocContext(matched.false_negatives),
    partial_matches: addDocContext(matched.partial_matches),
    class_mismatches: addDocContext(matched.class_mismatches),
    redaction: {
      expected,
      actual: actualRedacted,
      exact: redactionExact,
      surrounding_text_preserved: surroundingPreserved,
      offset_errors: errors,
    },
  };
}

function buildReport(engine, corpus, docResults, corpusSha256) {
  const categories = [];
  for (const doc of corpus.documents) {
    if (!categories.includes(doc.category)) categories.push(doc.category);
  }

  // The evaluated class universe is derived from the hand-labelled corpus
  // (plus classes the recognizers actually predicted), exactly like the
  // Python runner, so both engines report the same rows.
  const universe = new Set();
  for (const doc of corpus.documents) {
    for (const label of doc.labels) universe.add(label.class);
  }
  for (const docResult of docResults) {
    for (const pred of docResult.predictions) universe.add(pred.class);
    for (const fp of docResult.false_positives) universe.add(fp.class);
  }

  const byClassCounts = {};
  for (const cls of universe) {
    byClassCounts[cls] = { expected: 0, predicted: 0, tp: 0, fp: 0, fn: 0, partial_spans: 0 };
  }
  for (const docResult of docResults) {
    for (const label of docResult.labels) byClassCounts[label.class].expected += 1;
    for (const pred of docResult.predictions) byClassCounts[pred.class].predicted += 1;
    for (const fp of docResult.false_positives) byClassCounts[fp.class].fp += 1;
    for (const fn of docResult.false_negatives) byClassCounts[fn.class].fn += 1;
    for (const partial of docResult.partial_matches) {
      byClassCounts[partial.class].partial_spans += 1;
    }
  }
  const byClass = {};
  for (const cls of universe) {
    const counts = byClassCounts[cls];
    counts.tp = counts.expected - counts.fn;
    byClass[cls] = {
      expected: counts.expected,
      predicted: counts.predicted,
      tp: counts.tp,
      fp: counts.fp,
      fn: counts.fn,
      partial_spans: counts.partial_spans,
      ...metricCounts(counts.tp, counts.fp, counts.fn),
    };
  }

  const categoryCounts = {};
  for (const cat of categories) categoryCounts[cat] = emptyCounts();
  for (const docResult of docResults) addCounts(categoryCounts[docResult.category], docResult);
  const byCategory = {};
  for (const cat of categories) byCategory[cat] = finishCounts(categoryCounts[cat]);

  const overall = emptyCounts();
  for (const docResult of docResults) addCounts(overall, docResult);
  const summary = finishCounts(overall);
  const active = [...universe]
    .map((cls) => byClass[cls])
    .filter((entry) => entry.expected || entry.predicted);
  if (active.length) {
    summary.macro = {};
    for (const key of ['precision', 'recall', 'f1']) {
      summary.macro[key] = ratio(active.reduce((sum, entry) => sum + entry[key], 0), active.length);
    }
  } else {
    summary.macro = { precision: 0.0, recall: 0.0, f1: 0.0 };
  }

  const exactDocs = docResults.filter((d) => d.redaction.exact).length;
  const preservedDocs = docResults.filter((d) => d.redaction.surrounding_text_preserved).length;
  const offsetErrors = docResults.reduce((sum, d) => sum + d.redaction.offset_errors.length, 0);
  const mismatchDocuments = docResults
    .filter((d) => !d.redaction.exact || !d.redaction.surrounding_text_preserved || d.redaction.offset_errors.length)
    .map((d) => d.id);
  const redaction = {
    documents: docResults.length,
    exact_documents: exactDocs,
    exact_rate: ratio(exactDocs, docResults.length),
    surrounding_preserved_documents: preservedDocs,
    surrounding_preserved_rate: ratio(preservedDocs, docResults.length),
    offset_errors: offsetErrors,
    mismatch_documents: mismatchDocuments,
  };

  const failures = {
    false_positives: [],
    false_negatives: [],
    partial_matches: [],
    class_mismatches: [],
  };
  for (const docResult of docResults) {
    failures.false_positives.push(...docResult.false_positives);
    failures.false_negatives.push(...docResult.false_negatives);
    failures.partial_matches.push(...docResult.partial_matches);
    failures.class_mismatches.push(...docResult.class_mismatches);
  }

  const totalLabels = corpus.documents.reduce((sum, doc) => sum + doc.labels.length, 0);
  const totalChars = corpus.documents.reduce((sum, doc) => sum + Array.from(doc.text).length, 0);
  return {
    schema_version: SCHEMA_VERSION,
    engine,
    corpus: {
      version: corpus.version !== undefined ? corpus.version : null,
      description: corpus.description !== undefined ? corpus.description : null,
      offset_unit: corpus.offset_unit !== undefined ? corpus.offset_unit : null,
      documents: corpus.documents.length,
      labels: totalLabels,
      chars: totalChars,
      classes: universe.size,
      categories,
      sha256: corpusSha256,
    },
    summary,
    by_class: byClass,
    by_category: byCategory,
    redaction,
    failures,
    documents: docResults,
  };
}

function evaluateJavaScript(corpus, corpusSha256) {
  const docResults = [];
  for (const doc of corpus.documents) {
    const predictions = jsPredictions(doc.text);
    const actualRedacted = SR.redact(doc.text);
    docResults.push(scoreDocument(doc, predictions, actualRedacted));
  }
  return buildReport('javascript', corpus, docResults, corpusSha256);
}

// --- Markdown rendering --------------------------------------------------

function mdCell(value) {
  if (value === null || value === undefined) return '—';
  return String(value).replace(/\\/g, '\\\\').replace(/\|/g, '\\|').replace(/\n/g, '\\n');
}

function fmtMetric(value) {
  return Number(value).toFixed(3);
}

function renderMarkdown(report) {
  const lines = [];
  const corpus = report.corpus;
  const summary = report.summary;
  lines.push(
    `# SafeRouter PII recognizers — independent accuracy evaluation (${report.engine})`,
    '',
    `Corpus v${corpus.version} · ${corpus.documents} documents · ${corpus.labels} hand-labelled entities · ${corpus.classes} classes · sha256 \`${corpus.sha256}\``,
    '',
    '### Overall strict exact-match metrics',
    '',
    '| Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans | Class mismatches |',
    '|---|---|---|---|---|---|---|---|---|---|',
    `| ${summary.expected} | ${summary.predicted} | ${summary.tp} | ${summary.fp} | ${summary.fn} | ${fmtMetric(summary.precision)} | ${fmtMetric(summary.recall)} | ${fmtMetric(summary.f1)} | ${summary.partial_spans} | ${summary.class_mismatches} |`,
    '',
    `- Macro-average across active classes: precision ${fmtMetric(summary.macro.precision)}, recall ${fmtMetric(summary.macro.recall)}, F1 ${fmtMetric(summary.macro.f1)}.`,
    '- Partial spans and class-mismatch overlaps are listed separately below and count as both a false positive and a false negative in strict metrics.',
    '',
    '### Per entity class',
    '',
    '| Class | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial spans |',
    '|---|---|---|---|---|---|---|---|---|---|',
  );
  for (const [cls, m] of Object.entries(report.by_class)) {
    lines.push(
      `| ${cls} | ${m.expected} | ${m.predicted} | ${m.tp} | ${m.fp} | ${m.fn} | ${fmtMetric(m.precision)} | ${fmtMetric(m.recall)} | ${fmtMetric(m.f1)} | ${m.partial_spans} |`
    );
  }
  lines.push(
    '',
    '### Per corpus category',
    '',
    '| Category | Docs | Expected | Predicted | TP | FP | FN | Precision | Recall | F1 | Partial | Class mismatches |',
    '|---|---|---|---|---|---|---|---|---|---|---|---|',
  );
  for (const [cat, m] of Object.entries(report.by_category)) {
    lines.push(
      `| ${cat} | ${m.documents} | ${m.expected} | ${m.predicted} | ${m.tp} | ${m.fp} | ${m.fn} | ${fmtMetric(m.precision)} | ${fmtMetric(m.recall)} | ${fmtMetric(m.f1)} | ${m.partial_spans} | ${m.class_mismatches} |`
    );
  }
  const r = report.redaction;
  lines.push(
    '',
    '### Redaction',
    '',
    `- Exact label-derived redaction: **${r.exact_documents}/${r.documents}** documents (${fmtMetric(r.exact_rate)}).`,
    `- Surrounding text and offsets preserved relative to emitted spans: **${r.surrounding_preserved_documents}/${r.documents}** documents (${fmtMetric(r.surrounding_preserved_rate)}).`,
    `- Offset/redaction reconstruction errors: **${r.offset_errors}**.`,
  );
  if (r.mismatch_documents.length) {
    lines.push(`- Documents with redaction mismatch: ${r.mismatch_documents.map((x) => `\`${x}\``).join(', ')}`);
  } else {
    lines.push('- No redaction mismatches.');
  }

  const f = report.failures;
  lines.push('', '### False positives', '');
  if (f.false_positives.length) {
    lines.push('| Doc | Category | Class | Span | Source text | Strength | Kind |', '|---|---|---|---|---|---|---|');
    for (const fp of f.false_positives) {
      lines.push(
        `| ${mdCell(fp.doc_id)} | ${mdCell(fp.doc_category)} | ${mdCell(fp.class)} | ${fp.start}:${fp.end} | \`${mdCell(fp.source_text)}\` | ${mdCell(fp.strength)} | ${mdCell(fp.kind)} |`
      );
    }
  } else lines.push('None.');

  lines.push('', '### False negatives', '');
  if (f.false_negatives.length) {
    lines.push('| Doc | Category | Class | Span | Surface | Kind | Note |', '|---|---|---|---|---|---|---|');
    for (const fn of f.false_negatives) {
      lines.push(
        `| ${mdCell(fn.doc_id)} | ${mdCell(fn.doc_category)} | ${mdCell(fn.class)} | ${fn.start}:${fn.end} | \`${mdCell(fn.surface)}\` | ${mdCell(fn.kind)} | ${mdCell(fn.note)} |`
      );
    }
  } else lines.push('None.');

  lines.push('', '### Partial-span matches (same class, different span)', '');
  if (f.partial_matches.length) {
    lines.push('| Doc | Class | Expected span | Predicted span | Overlap | Expected text | Predicted text |', '|---|---|---|---|---|---|---|');
    for (const item of f.partial_matches) {
      lines.push(
        `| ${mdCell(item.doc_id)} | ${mdCell(item.class)} | ${item.expected.start}:${item.expected.end} | ${item.predicted.start}:${item.predicted.end} | ${item.overlap_chars} | \`${mdCell(item.expected.surface)}\` | \`${mdCell(item.predicted.source_text)}\` |`
      );
    }
  } else lines.push('None.');

  lines.push('', '### Class-mismatch overlaps', '');
  if (f.class_mismatches.length) {
    lines.push('| Doc | Expected class | Expected span | Predicted class | Predicted span | Exact span | Overlap |', '|---|---|---|---|---|---|---|');
    for (const item of f.class_mismatches) {
      lines.push(
        `| ${mdCell(item.doc_id)} | ${mdCell(item.expected.class)} | ${item.expected.start}:${item.expected.end} | ${mdCell(item.predicted.class)} | ${item.predicted.start}:${item.predicted.end} | ${item.exact_span ? 'yes' : 'no'} | ${item.overlap_chars} |`
      );
    }
  } else lines.push('None.');
  return `${lines.join('\n')}\n`;
}

// --- CLI -----------------------------------------------------------------

function parseArgs(argv) {
  const args = { json: false, corpus: CORPUS_PATH, outputDir: null };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--json') args.json = true;
    else if (arg === '--corpus') {
      i += 1;
      if (i >= argv.length) throw new Error('--corpus requires a path');
      args.corpus = argv[i];
    } else if (arg === '--output-dir') {
      i += 1;
      if (i >= argv.length) throw new Error('--output-dir requires a path');
      args.outputDir = argv[i];
    } else if (arg === '--help' || arg === '-h') {
      process.stdout.write(
        'Usage: node evaluation/run.mjs [--json] [--corpus PATH] [--output-dir DIR]\n'
      );
      process.exit(0);
    } else {
      throw new Error(`unknown argument: ${arg}`);
    }
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const { corpus, sha256 } = loadCorpus(args.corpus);
  const report = evaluateJavaScript(corpus, sha256);
  const json = `${JSON.stringify(report, null, 2)}\n`;
  const markdown = renderMarkdown(report);
  if (args.outputDir) {
    fs.mkdirSync(args.outputDir, { recursive: true });
    fs.writeFileSync(path.join(args.outputDir, 'report.json'), json, 'utf8');
    fs.writeFileSync(path.join(args.outputDir, 'report.md'), markdown, 'utf8');
  }
  process.stdout.write(args.json ? json : markdown);
}

try {
  main();
} catch (error) {
  process.stderr.write(`evaluation error: ${error && error.stack ? error.stack : error}\n`);
  process.exit(1);
}
