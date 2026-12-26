// The classic global build must load without ESM/import support, attach
// globalThis.SR, and behave exactly like the ESM entry point.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import SR, { detect, countMatches, redact } from './index.js';

const bundle = fs.readFileSync(
  new URL('./pii-recognizers.global.js', import.meta.url),
  'utf8'
);

function loadClassic() {
  const context = { console };
  vm.createContext(context);
  vm.runInContext(bundle, context, { filename: 'pii-recognizers.global.js' });
  return context;
}

test('classic global build loads offline and exposes SR', () => {
  const context = loadClassic();
  const classic = context.SR;
  assert.ok(classic, 'globalThis.SR was not attached');
  assert.equal(classic.CLASSES.length, 53);
  assert.ok(classic.CLASSES.includes('credit_card'));
  assert.ok(classic.CLASSES.includes('dob'));
  assert.equal(classic.CLASSES.includes('creditcard'), false);
  assert.equal(typeof classic.detect, 'function');
  assert.equal(typeof classic.redact, 'function');
  assert.equal(typeof classic.countMatches, 'function');
  assert.equal(typeof classic.canonicalize, 'function');
  assert.equal(typeof classic.getRecognizers, 'function');
  assert.equal(typeof classic.verhoeffValid, 'function');
  assert.equal(typeof classic.luhnValid, 'function');
  assert.equal(classic.validMatch('pan', 'ABCDE1234F'), true);
  assert.equal(classic.validMatch('creditcard', '4111 1111 1111 1111'), true);
  assert.equal(classic.PLACEHOLDERS.credit_card, '<CREDIT_CARD>');
});

test('classic global build parses with identical results to the ESM entry', () => {
  const context = loadClassic();
  const classic = context.SR;
  const text = 'Mail a@example.com, PAN ABCDE1234F, SSN 123-45-6789';
  for (const options of [
    undefined,
    { regions: ['IN'] },
    { regions: ['US'] },
    { regions: ['EU'], includeGlobal: false },
    { countries: ['SG'], includeGlobal: false },
  ]) {
    assert.deepEqual(
      JSON.parse(JSON.stringify(classic.detect(text, options))),
      JSON.parse(JSON.stringify(detect(text, options)))
    );
    assert.deepEqual(
      JSON.parse(JSON.stringify(classic.countMatches(text, options))),
      JSON.parse(JSON.stringify(countMatches(text, options)))
    );
    assert.equal(
      options === undefined ? classic.redact(text) : classic.redact(text, options),
      options === undefined ? redact(text) : redact(text, options)
    );
  }
  assert.equal(
    classic.redact('card 4111 1111 1111 1111', { classes: ['creditcard'] }),
    'card <CREDIT_CARD>'
  );
});

test('classic global build contains no runtime network or module loading', () => {
  assert.equal(/\b(?:fetch|XMLHttpRequest|WebSocket|EventSource)\s*\(/.test(bundle), false);
  assert.equal(/\b(?:require|import)\s*\(/.test(bundle), false);
  assert.equal(/\bimport\s+[^;]*\bfrom\b/.test(bundle), false);
});
