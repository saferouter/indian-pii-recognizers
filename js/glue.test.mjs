// Trailing glued numbers (expiry dates, CVVs, issue years, references) used
// to be absorbed by greedy digit-run matches and fail validation with no
// retry, hiding the identifier — or (for UPI/ABHA addresses) matched the
// front of an email hostname. Mirrors tests/test_glue.py.
import test from 'node:test';
import assert from 'node:assert/strict';
import SR from './index.js';

test('a trailing glued number does not hide a payment card', () => {
  for (const [text, match, redacted] of [
    ['card 4111 1111 1111 1111 12/27', '4111 1111 1111 1111', 'card <CREDIT_CARD> 12/27'],
    ['card 4111111111111111 123', '4111111111111111', 'card <CREDIT_CARD> 123'],
    ['card 4111 1111 1111 1111 2027', '4111 1111 1111 1111', 'card <CREDIT_CARD> 2027'],
    ['card 4111 1111 1111 1111 123', '4111 1111 1111 1111', 'card <CREDIT_CARD> 123'],
  ]) {
    const found = SR.detect(text);
    assert.equal(found.length, 1, text);
    assert.equal(found[0].class, 'credit_card');
    assert.equal(found[0].text, match, text);
    assert.equal(found[0].canonical, '4111111111111111', text);
    assert.equal(SR.redact(text), redacted, text);
  }
});

test('an ungrouped glued run is not a card', () => {
  // Without separator boundaries the card prefix cannot be distinguished
  // from the glued digits; no card is reported (a weak bank candidate may
  // claim the run, as before the fix).
  const found = SR.detect('card 41111111111111112027');
  assert.equal(found.length, 1);
  assert.equal(found[0].class, 'bank');
  assert.equal(found[0].strength, 'weak');
});

test('a trailing glued number does not hide an Aadhaar number', () => {
  for (const [text, match, redacted] of [
    ['Aadhaar 2345 6789 0124 2026', '2345 6789 0124', 'Aadhaar <AADHAAR> 2026'],
    ['Aadhaar 2345-6789-0124 2026', '2345-6789-0124', 'Aadhaar <AADHAAR> 2026'],
  ]) {
    const found = SR.detect(text);
    assert.equal(found.length, 1, text);
    assert.equal(found[0].class, 'aadhaar');
    assert.equal(found[0].text, match, text);
    assert.equal(SR.redact(text), redacted, text);
  }
  // An invalid Aadhaar stays rejected even with glue around it (the
  // coincidental Luhn-valid card claim over the whole run predates this
  // fix and is unchanged).
  assert.ok(
    !SR.detect('Aadhaar 2345 6789 0125 2026').some((m) => m.class === 'aadhaar')
  );
});

test('trailing glued numbers do not hide mobile numbers', () => {
  for (const [text, expected] of [
    ['call 9876543210 123', ['mobile', '9876543210']],
    ['call 98765 43210 123', ['mobile', '98765 43210']],
    ['call +91 98765 43210 123', ['mobile91', '+91 98765 43210']],
  ]) {
    const found = SR.detect(text);
    assert.equal(found.length, 1, text);
    assert.deepEqual([found[0].class, found[0].text], expected, text);
  }
});

test('trailing glued numbers do not hide an ABHA number', () => {
  const glued = SR.detect('ABHA 12-3456-7890-1234 5678');
  assert.equal(glued.length, 1);
  assert.equal(glued[0].class, 'abha');
  assert.equal(glued[0].text, '12-3456-7890-1234');
  // The legacy 16-digit form wins over its valid 14-digit prefix.
  const legacy = SR.detect('ABHA 12-3456-7890-1234-56 78');
  assert.equal(legacy.length, 1);
  assert.equal(legacy[0].text, '12-3456-7890-1234-56');
});

test('trailing glued numbers do not hide a Singapore phone number', () => {
  const found = SR.detect('call 8123 4567 1234');
  assert.equal(found.length, 1);
  assert.equal(found[0].class, 'sg_phone');
  assert.equal(found[0].text, '8123 4567');
});

test('a following word does not hide an IBAN', () => {
  for (const [text, match] of [
    ['BE68539007547034 from John', 'BE68539007547034'],
    ['BE68 5390 0754 7034 then pay', 'BE68 5390 0754 7034'],
    ['IBAN DE89 3704 0044 0532 0130 00 paid', 'DE89 3704 0044 0532 0130 00'],
    ['GB82 WEST 1234 5698 7654 32 paid', 'GB82 WEST 1234 5698 7654 32'],
  ]) {
    const found = SR.detect(text);
    assert.equal(found.length, 1, text);
    assert.equal(found[0].class, 'iban');
    assert.equal(found[0].text, match, text);
  }
  // Lowercase input keeps matching, and a wrong country length is not
  // reported even when a longer shape would fit.
  assert.equal(SR.detect('be68539007547034')[0].canonical, 'BE68539007547034');
  assert.deepEqual(SR.detect('DE68539007547034 from John'), []);
});

test('a UPI handle is not reported for the front of an email hostname', () => {
  assert.deepEqual(SR.detect('pay john@gmail.com', { classes: ['upi'] }), []);
  assert.equal(
    SR.redact('pay john@gmail.com', { classes: ['upi'] }),
    'pay john@gmail.com'
  );
  assert.equal(SR.detect('pay john@gmail.com')[0].class, 'email');
  // A real UPI handle without a hostname suffix still matches.
  assert.deepEqual(
    SR.detect('pay priya@okhdfcbank', { classes: ['upi'] }).map((m) => m.text),
    ['priya@okhdfcbank']
  );
  // An ABHA address is not reported inside a dotted hostname either.
  assert.deepEqual(
    SR.detect('mail x@abdm.com', { classes: ['abha_address'] }),
    []
  );
});

test('a card followed by a long glued digit sequence is still detected', () => {
  // The run pattern has no upper length limit: a finite bound would
  // re-hide the card whenever a longer digit sequence follows.
  for (const tail of [
    '12345678901234567890',
    '1234567890123456789012345678901234567890',
  ]) {
    const text = `card 4111 1111 1111 1111 ${tail}`;
    const found = SR.detect(text);
    assert.equal(found.length, 1, text);
    assert.equal(found[0].class, 'credit_card');
    assert.equal(found[0].text, '4111 1111 1111 1111', text);
    assert.equal(found[0].canonical, '4111111111111111', text);
    assert.equal(SR.redact(text), `card <CREDIT_CARD> ${tail}`, text);
  }
  // Ungrouped card prefix with a long glued run: the separator boundary
  // after the card disambiguates the split.
  const ungrouped = SR.detect('card 4111111111111111 12345678901234567890');
  assert.equal(ungrouped.length, 1);
  assert.equal(ungrouped[0].class, 'credit_card');
  assert.equal(ungrouped[0].text, '4111111111111111');
});

test('narrow() must return offsets inside the matched span', () => {
  // Registration is file-local: node --test runs this file in its own
  // process, and the tests here do not pin recognizer counts.
  // `narrowResult` holds match-relative offsets, a non-object error value,
  // or null (the rejection path).
  let narrowResult = null;
  SR.registerRecognizer({
    id: 'narrow_test',
    entityType: 'NARROW_TEST',
    category: 'personal',
    region: 'GLOBAL',
    countries: [],
    sensitivity: 'low',
    description: 'narrow contract probe',
    regex: /NARROWBOOM[0-9]{4}/g,
    placeholder: '<NARROW_TEST>',
    priority: 9999,
    narrow: (raw, match) => {
      if (narrowResult === null || typeof narrowResult === 'string') return narrowResult;
      return { start: match.start + narrowResult.start, end: match.start + narrowResult.end };
    },
  });
  try {
    // Valid narrowing keeps the span inside the match.
    narrowResult = { start: 0, end: 10 };
    const ok = SR.detect('x NARROWBOOM1234 y');
    assert.deepEqual(ok.map((m) => [m.class, m.text]), [['narrow_test', 'NARROWBOOM']]);

    const text = 'x NARROWBOOM1234 y';
    for (const bad of [
      { start: 0, end: 999 },
      { start: -3, end: 10 },
      { start: 2, end: 2 },
      { start: '0', end: 10 },
      'NARROWBOOM1234',
      null,
    ]) {
      narrowResult = bad;
      if (bad === null) {
        // A falsy return is the documented rejection path, not an error.
        assert.deepEqual(SR.detect(text), [], JSON.stringify(bad));
      } else {
        assert.throws(
          () => SR.detect(text),
          TypeError,
          JSON.stringify(bad)
        );
      }
    }
  } finally {
    narrowResult = null;
  }
});

test('the first number of a glued run wins and the rest stays detected', () => {
  // A separator-glued pair of phones: the old guard missed the first one
  // entirely. Both numbers are still detected; the second was and remains
  // a US-phone-shape claim under the global scope.
  const found = SR.detect('call 9876543210 9876543210');
  assert.deepEqual(
    found.map((m) => m.text),
    ['9876543210', '9876543210']
  );
});
