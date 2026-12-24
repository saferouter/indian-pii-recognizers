// Node side of the benchmark parity check: reads {"texts": [...]} on
// stdin and prints one result per document with legacy count summaries and
// full ordered detections (spans, text, strength, validation, taxonomy,
// canonical value, placeholder and redacted output). Kept out of the library — this exists
// only so bench/run.py can compare the Python reference against the JS port
// over the same corpus.
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
require('../js/indian-pii.js');
const SR = globalThis.SR;

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => { raw += chunk; });
process.stdin.on('end', () => {
  const { texts } = JSON.parse(raw);
  const out = texts.map((t) => {
    const m = SR.countMatches(t);
    const matches = SR.detect(t).map((item) => ({
      class: item.dataClass,
      text: item.text,
      start: item.start,
      end: item.end,
      strength: item.strength,
      validated: item.validated,
      entity_type: item.entityType,
      category: item.category,
      canonical: SR.canonicalize(item.dataClass, item.text),
      placeholder: SR.PLACEHOLDERS[item.dataClass],
    }));
    return {
      counts: m.counts,
      strongCounts: m.strongCounts,
      total: m.total,
      strongTotal: m.strongTotal,
      matches,
      redacted: SR.redact(t),
    };
  });
  process.stdout.write(JSON.stringify(out));
});
