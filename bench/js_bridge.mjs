// Node side of the benchmark parity check: reads {"texts": [...]} on
// stdin and prints one result per document with count summaries and full
// ordered detections (spans, text, strength, validation, taxonomy,
// canonical value, placeholder and redacted output). Kept out of the
// library — this exists only so bench/run.py can compare the Python
// implementation against the classic browser bundle over the same corpus.
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
require('../js/pii-recognizers.global.js');
const SR = globalThis.SR;

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => { raw += chunk; });
process.stdin.on('end', () => {
  const { texts } = JSON.parse(raw);
  const out = texts.map((t) => {
    const m = SR.countMatches(t);
    const matches = SR.detect(t).map((item) => ({
      class: item.class,
      text: item.text,
      start: item.start,
      end: item.end,
      strength: item.strength,
      validated: item.validated,
      entity_type: item.entity_type,
      category: item.category,
      canonical: SR.canonicalize(item.class, item.text),
      placeholder: SR.PLACEHOLDERS[item.class],
    }));
    return {
      counts: m.counts,
      strong_counts: m.strong_counts,
      total: m.total,
      strong_total: m.strong_total,
      matches,
      redacted: SR.redact(t),
    };
  });
  process.stdout.write(JSON.stringify(out));
});
