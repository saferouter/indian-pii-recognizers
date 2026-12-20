// Node side of the benchmark parity check: reads {"texts": [...]} on
// stdin, prints [{"counts":…, "strongCounts":…, "total":…, "strongTotal":…}, …].
// Kept out of the library — this exists only so bench/run.py can compare
// the Python reference against the JS port over the same corpus.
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
    return {
      counts: m.counts,
      strongCounts: m.strongCounts,
      total: m.total,
      strongTotal: m.strongTotal,
    };
  });
  process.stdout.write(JSON.stringify(out));
});
