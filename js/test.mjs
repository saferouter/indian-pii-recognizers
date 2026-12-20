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
    const result = SR.countMatches(v.text);
    assert.deepEqual(Object.keys(result.counts).sort(), [...v.classes].sort());
    if (v.strong) {
      assert.deepEqual(
        Object.keys(result.strongCounts).sort(),
        [...v.strong].sort(),
        'strong classes must match the vector too'
      );
    }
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

// A large @-free paste must not trigger quadratic backtracking in the
// email rule (quadratic before the @-gate: 100k chars took ~19 s).
test('large @-free paste scans quickly', () => {
  const text = 'a'.repeat(100000);
  const start = Date.now();
  const result = SR.countMatches(text);
  assert.equal(result.total, 0);
  assert.ok(Date.now() - start < 2000, 'scan took too long');
});

// One '@' that cannot complete a match used to make the email rule
// quadratic from every start position (200k chars took ~74 s here). The
// bounded local part and the run-start lookbehind keep it linear.
test('one @ in a long run is not quadratic', () => {
  const text = 'a'.repeat(200000) + '@' + 'a'.repeat(100000) + ' end rajesh@example.com';
  const start = Date.now();
  const found = SR.countMatches(text);
  const ms = Date.now() - start;
  assert.equal(found.counts.email, 1);
  assert.ok(ms < 5000, `scan took ${ms}ms — quadratic behaviour is back`);
});

// RFC 5321 caps the local part at 64 characters; the scan bounds its match
// the same way. A longer run still yields the class — only the reported
// span shrinks to the last 64 characters of it.
test('a long local part is still detected', () => {
  assert.deepEqual(SR.countMatches('x'.repeat(100) + '@example.com').counts, { email: 1 });
});

// Span claiming used to rescan every accepted span per candidate: this
// exact input took ~1.8s, and 100k matches took ~29s. The interval index
// keeps claiming near-linear in the number of matches.
test('match-dense text is not quadratic', () => {
  const text = '9876543210\n'.repeat(20000);
  const start = Date.now();
  const found = SR.countMatches(text);
  const ms = Date.now() - start;
  assert.equal(found.total, 20000);
  assert.ok(ms < 1000, `scan took ${ms}ms — quadratic claiming is back`);
});

// mobile claims the 10-digit runs first; bank may only take the 12-digit
// number the mobile shape cannot cover.
test('cross-class claiming still applies', () => {
  const r = SR.countMatches('Savings 9876543210 neft 9876543210 rtgs 123456789012');
  assert.deepEqual(r.counts, { mobile: 2, bank: 1 });
});

// IFSC is matched case-insensitively, so the shape also fits junk like
// 'item0000001'; a lowercase code is only strong when bank context
// vouches for it, an uppercase prefix is strong on its own.
test('ifsc strength: uppercase stands, lowercase needs context', () => {
  assert.deepEqual(SR.countMatches('HDFC0001234').strongCounts, { ifsc: 1 });
  const junk = SR.countMatches('item0000001');
  assert.equal(junk.counts.ifsc, 1, 'still detected');
  assert.deepEqual(junk.strongCounts, {}, 'but not strong');
  assert.deepEqual(SR.countMatches('neft hdfc0001234').strongCounts, { ifsc: 1 });
});

// Non-ASCII digits normalise before matching.
test('devanagari digits are normalised', () => {
  assert.equal(SR.normalizeDigits('२३४५'), '2345');
  assert.equal(SR.normalizeDigits('４１１１'), '4111');
  assert.equal(SR.normalizeDigits('abc १२३'), 'abc 123');
});
