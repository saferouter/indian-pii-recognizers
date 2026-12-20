// Shared identifier vectors for the JavaScript implementation.
// The Python test suite reads js/vectors.json too, so the two rule sets
// cannot drift apart silently.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
require('./indian-pii.js');
const SR = globalThis.SR;
const vectors = JSON.parse(fs.readFileSync(new URL('./vectors.json', import.meta.url)));

for (const v of vectors) {
  test(v.text, () => {
    const counts = SR.countMatches(v.text).counts;
    assert.deepEqual(Object.keys(counts).sort(), [...v.classes].sort());
  });
}

// Degenerate input must agree with the Python implementation.
test('empty and non-digit input', () => {
  assert.equal(SR.verhoeffValid(''), false);
  assert.equal(SR.luhnValid(''), false);
  assert.equal(SR.verhoeffValid('abcd'), false);
  assert.equal(SR.luhnValid('abcd'), false);
  assert.throws(() => SR.verhoeffCheckDigit(''));
  assert.throws(() => SR.luhnCheckDigit(''));
});
