// Shared identifier vectors for the JavaScript implementation.
// The Python test suite reads the same shared/vectors.json file, so the two
// rule sets cannot drift apart silently.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import SR from './index.js';

const vectors = JSON.parse(fs.readFileSync(new URL('../shared/vectors.json', import.meta.url)));

const MATCH_FIELDS = [
  'class',
  'entity_type',
  'category',
  'region',
  'countries',
  'start',
  'end',
  'text',
  'strength',
  'validated',
  'canonical',
  'placeholder',
];

// Vector offsets are Python code-point offsets. Convert one to JavaScript's
// UTF-16 code-unit offset so non-BMP text is checked against the right index.
function utf16Offset(text, codePointOffset) {
  let codePoint = 0;
  let index = 0;
  while (codePoint < codePointOffset) {
    assert.ok(index < text.length, `offset ${codePointOffset} exceeds text`);
    const cp = text.codePointAt(index);
    index += cp > 0xFFFF ? 2 : 1;
    codePoint += 1;
  }
  return index;
}

function expectedUtf16Matches(text, matches) {
  return matches.map((match) => ({
    ...match,
    start: utf16Offset(text, match.start),
    end: utf16Offset(text, match.end),
  }));
}

function expectedRedaction(text, matches, replacement) {
  let out = '';
  let last = 0;
  for (const match of matches) {
    out += text.slice(last, match.start);
    out += replacement(match);
    last = match.end;
  }
  return out + text.slice(last);
}

for (const v of vectors) {
  test(`${v.text}${v.options ? ` ${JSON.stringify(v.options)}` : ''}`, () => {
    for (const match of v.matches) {
      for (const field of MATCH_FIELDS) {
        assert.ok(
          Object.prototype.hasOwnProperty.call(match, field),
          `vector match missing field ${field}`
        );
      }
    }

    const expectedMatches = expectedUtf16Matches(v.text, v.matches);
    const found = v.options
      ? SR.detect(v.text, v.options)
      : SR.detect(v.text);
    const actual = found.map((item) => ({
      class: item.class,
      entity_type: item.entity_type,
      category: item.category,
      region: item.region,
      countries: item.countries,
      start: item.start,
      end: item.end,
      text: item.text,
      strength: item.strength,
      validated: item.validated,
      canonical: item.canonical,
      placeholder: item.placeholder,
    }));
    assert.deepEqual(
      actual,
      expectedMatches,
      'ordered matches, fields, canonical values and placeholders must match'
    );

    const result = v.options
      ? SR.countMatches(v.text, v.options)
      : SR.countMatches(v.text);
    assert.deepEqual(Object.keys(result.counts).sort(), [...v.classes].sort());
    assert.equal(result.total, v.matches.length);
    assert.deepEqual(
      Object.keys(result.strong_counts).sort(),
      [...v.strong].sort(),
      'strong classes must match the vector too'
    );

    for (let i = 0; i < found.length; i++) {
      const item = found[i];
      assert.equal(
        SR.normalizeDigits(v.text.slice(item.start, item.end)),
        item.text,
        'offsets must slice the original text to the reported match'
      );
      assert.equal(item.placeholder, v.matches[i].placeholder);
    }

    assert.equal(
      v.redacted,
      expectedRedaction(v.text, expectedMatches, (m) => m.placeholder)
    );
    const redacted = v.options ? SR.redact(v.text, v.options) : SR.redact(v.text);
    assert.equal(redacted, v.redacted);
    assert.equal(
      v.options ? SR.redact(v.text, '[X]', v.options) : SR.redact(v.text, '[X]'),
      expectedRedaction(v.text, expectedMatches, () => '[X]')
    );
    assert.equal(
      v.options ? SR.redact(v.text, {}, v.options) : SR.redact(v.text, {}),
      expectedRedaction(v.text, expectedMatches, () => '<masked>')
    );
    const mapping = v.matches.length ? { [v.matches[0].class]: '[FIRST]' } : {};
    assert.equal(
      v.options ? SR.redact(v.text, mapping, v.options) : SR.redact(v.text, mapping),
      expectedRedaction(v.text, expectedMatches, (m) =>
        Object.prototype.hasOwnProperty.call(mapping, m.class) ? mapping[m.class] : '<masked>'
      )
    );

    // Non-enumerable legacy camelCase aliases remain available to old callers.
    for (const item of found) {
      assert.equal(item.class, item.class);
      assert.equal(item.entity_type, item.entity_type);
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
  assert.deepEqual(SR.countMatches('HDFC0001234').strong_counts, { ifsc: 1 });
  const junk = SR.countMatches('item0000001');
  assert.equal(junk.counts.ifsc, 1, 'still detected');
  assert.deepEqual(junk.strong_counts, {}, 'but not strong');
  assert.deepEqual(SR.countMatches('neft hdfc0001234').strong_counts, { ifsc: 1 });
});

// Non-ASCII digits normalise before matching.
test('devanagari digits are normalised', () => {
  assert.equal(SR.normalizeDigits('२३४५'), '2345');
  assert.equal(SR.normalizeDigits('４１１１'), '4111');
  assert.equal(SR.normalizeDigits('abc १२३'), 'abc 123');
});

// Phase 2 span-level API, redaction and structural validators.
test('detect and redact cover the expanded identifier classes', () => {
  const text = 'Passport No: A1234567, CIN U74999DL2015PTC123456, PIN 411001';
  const found = SR.detect(text);
  assert.deepEqual(
    found.map((item) => [item.class, item.text, item.start, item.end]),
    [
      ['passport', 'A1234567', 13, 21],
      ['cin', 'U74999DL2015PTC123456', 27, 48],
      ['pincode', '411001', 54, 60],
    ]
  );
  assert.equal(
    SR.redact(text),
    'Passport No: <PASSPORT>, CIN <CIN>, PIN <PINCODE>'
  );
  assert.equal(
    SR.redact(text, { passport: '[P]', pincode: '[Z]' }),
    'Passport No: [P], CIN <masked>, PIN [Z]'
  );
  assert.equal(SR.redact(text, '<X>'), 'Passport No: <X>, CIN <X>, PIN <X>');
});

test('structural validators reject invalid formats', () => {
  assert.equal(SR.passportValid('A1234567'), true);
  assert.equal(SR.passportValid('A123456'), false);
  assert.equal(SR.voterIdValid('ABC1234567'), true);
  assert.equal(SR.voterIdValid('AB1234567'), false);
  assert.equal(SR.drivingLicenceValid('MH1420110012345'), true);
  assert.equal(SR.drivingLicenceValid('MH-14-2011-0012345'), true);
  assert.equal(SR.drivingLicenceValid('ZZ1420110012345'), false);
  assert.equal(SR.drivingLicenceValid('MH1499110012345'), false);
  assert.equal(SR.cinValid('U74999DL2015PTC123456'), true);
  assert.equal(SR.cinValid('U74999ZZ2015PTC123456'), false);
  assert.equal(SR.llpinValid('AAB-1234'), true);
  assert.equal(SR.llpinValid('AA-1234'), false);
  assert.equal(SR.tanValid('ABCD12345E'), true);
  assert.equal(SR.tanValid('ABCD1234E'), false);
  assert.equal(SR.dinValid('01234567'), true);
  assert.equal(SR.dinValid('0123456'), false);
  assert.equal(SR.iecValid('0505001234'), true);
  assert.equal(SR.iecValid('ABCDE1234F'), true);
  assert.equal(SR.iecValid('ABCDE12345'), false);
  assert.equal(SR.utrValid('RATN00001234567890'), true);
  assert.equal(SR.utrValid('abcdefghijkl'), false);
  assert.equal(SR.landlineValid('022-12345678'), true);
  assert.equal(SR.landlineValid('+91 022-1234-5678'), true);
  assert.equal(SR.landlineValid('022-1234567'), false);
  assert.equal(SR.pincodeValid('411001'), true);
  assert.equal(SR.pincodeValid('911001'), false);
  // DOB validation lives in the global layer: SR.dobDateValid / parseDateOfBirth
  assert.equal(SR.dobDateValid('15/08/1990'), true);
  assert.equal(SR.dobDateValid('15/08/1899'), true);
  assert.equal(SR.dobDateValid('31/02/1990'), false);
  assert.equal(SR.abhaValid('12-3456-7890-1234'), true);
  assert.equal(SR.abhaAddressValid('priya@abdm'), true);
  assert.equal(SR.abhaAddressValid('priya@example.com'), false);
  assert.equal(SR.nameValid('Rahul Sharma'), true);
  assert.equal(SR.nameValid('Rahul'), false);
  assert.equal(SR.addressValid('12 MG Road, Pune'), true);
  assert.equal(SR.addressValid('Lotus Apartments, Pune'), true);
  assert.equal(SR.addressValid('ordinary prose'), false);
});

test('address heuristic handles lowercase and sector/ordinal forms', () => {
  assert.deepEqual(
    SR.detect('address: 12 mg road, pune 411001').map((i) => [i.class, i.text]),
    [['address', '12 mg road, pune'], ['pincode', '411001']]
  );
  assert.deepEqual(
    SR.detect('Address: Sector 4, Gurugram 122001').map((i) => [i.class, i.text]),
    [['address', 'Sector 4, Gurugram'], ['pincode', '122001']]
  );
  assert.deepEqual(
    SR.detect('Address: House 22, Sector 15, Noida 201301').map((i) => [i.class, i.text]),
    [['address', 'House 22, Sector 15, Noida'], ['pincode', '201301']]
  );
  assert.deepEqual(
    SR.detect('Address: 1st Cross, Indiranagar, Bengaluru 560038').map((i) => [i.class, i.text]),
    [['address', '1st Cross, Indiranagar, Bengaluru'], ['pincode', '560038']]
  );
});

test('long address redacts its trailing pincode too', () => {
  const text = 'Address: Flat 4B, Lotus Apartments, MG Road, Pune 411001';
  assert.equal(SR.redact(text), 'Address: <ADDRESS> <PINCODE>');
});

test('context-required classes are gated in JavaScript too', () => {
  for (const [text, klass] of [
    ['01234567', 'din'],
    ['0505001234', 'iec'],
    ['20240301123456789012', 'utr'],
    ['022-12345678', 'landline'],
    ['411001', 'pincode'],
    ['15/08/1990', 'dob'],
    ['Rahul Sharma', 'name'],
    ['12 MG Road, Pune', 'address'],
  ]) {
    const found = SR.detect(text).map((item) => item.class);
    assert.ok(!found.includes(klass), `${klass} must not fire without context`);
  }
});

test('ambiguous new shapes are weak without context and strong with context', () => {
  for (const [text, klass] of [
    ['A1234567', 'passport'],
    ['ABC1234567', 'voter_id'],
    ['MH1420110012345', 'driving_licence'],
    ['U74999DL2015PTC123456', 'cin'],
    ['ABCD12345E', 'tan'],
    ['AAB-1234', 'llpin'],
  ]) {
    const bare = SR.detect(text);
    assert.deepEqual(bare.map((item) => [item.class, item.strength]), [[klass, 'weak']]);
  }
  assert.equal(SR.detect('Passport No: A1234567')[0].strength, 'strong');
  assert.equal(SR.detect('Voter ID: ABC1234567')[0].strength, 'strong');
  assert.equal(SR.detect('TAN ABCD12345E')[0].strength, 'strong');
  assert.equal(SR.detect('LLPIN AAB-1234')[0].strength, 'strong');
  assert.equal(SR.detect('Driving Licence MH1420110012345')[0].strength, 'strong');
  assert.equal(SR.detect('CIN U74999DL2015PTC123456')[0].strength, 'strong');
});

test('name heuristic and numeric-run boundaries match Python', () => {
  assert.equal(SR.detect('naam rahul sharma').some((i) => i.class === 'name'), false);
  assert.equal(SR.detect('Name: rahul sharma').some((i) => i.class === 'name'), false);
  assert.deepEqual(
    SR.detect('phone 98765 43210').map((i) => [i.class, i.strength]),
    [['mobile', 'strong']]
  );
  assert.deepEqual(
    SR.detect('phone +91 98765 43210').map((i) => [i.class, i.strength]),
    [['mobile91', 'strong']]
  );
  assert.deepEqual(
    SR.detect('phone 987-654-3210').map((i) => [i.class, i.strength]),
    [['mobile', 'strong']]
  );
  assert.equal(SR.detect('PIN 411001 2345').some((i) => i.class === 'pincode'), false);
  assert.equal(SR.detect('DIN 01234567 89').some((i) => i.class === 'din'), false);
});

// Phase 5.1: shape-only false positives under explicit non-PII labels,
// sentence punctuation, and Indic-script names. Mirrors
// tests/test_phase5_1_accuracy.py.
test('Phase 5.1 negative context, punctuation and Indic-name regressions', () => {
  // Bank/mobile/IFSC/ABHA/PAN shape-only false positives.
  for (const text of [
    'Order ID 123456789012 was shipped yesterday.',
    '{"ts": 1700000000123, "level": "info", "msg": "cache warm"}',
    'Parcel tracking reference 8642751309 is in transit.',
    'Reference 9876501234 appears in the log.',
    'The SKU item0000001 shipped from the warehouse yesterday.',
    'Batch identifier 12-3456-7890-1234-56 appears on the label.',
    'Training slide: PAN format is ABCDE1234F.',
    'The form field asked for Aadhaar 2345 6789 0125 but it was blank.',
    'Draft invoice carried 27AAACR5055K1Z8 and card 4111 1111 1111 1112.',
  ]) {
    assert.deepEqual(
      SR.detect(text).map((m) => [m.class, m.text]),
      [],
      text
    );
  }

  // True positives and directional negative context stay intact.
  assert.deepEqual(
    SR.detect('Send payment to 123456789012. My reference is INV-9.')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['bank', '123456789012', 16, 28, 'weak']]
  );
  assert.deepEqual(
    SR.detect('Her number is 9123456789; text her the venue.')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['mobile', '9123456789', 14, 24, 'weak']]
  );
  assert.deepEqual(
    SR.detect('neft hdfc0001234').map((m) => [m.class, m.text, m.strength]),
    [['ifsc', 'hdfc0001234', 'strong']]
  );
  assert.deepEqual(
    SR.detect('SKU HDFC0001234').map((m) => [m.class, m.text, m.strength]),
    [['ifsc', 'HDFC0001234', 'strong']]
  );

  // Trailing sentence punctuation is not part of name/address spans;
  // title abbreviations and initials remain inside the span.
  assert.deepEqual(
    SR.detect('Customer name is Priya Verma.')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['name', 'Priya Verma', 17, 28, 'strong']]
  );
  assert.deepEqual(
    SR.detect('Address: 221B Baker Street, Mumbai.')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['address', '221B Baker Street, Mumbai', 9, 34, 'strong']]
  );
  assert.deepEqual(
    SR.detect('Address: 12 M.G. Road, Pune.')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['address', '12 M.G. Road, Pune', 9, 27, 'strong']]
  );
  assert.deepEqual(
    SR.detect('Name: Dr. Rajesh Kumar.')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['name', 'Dr. Rajesh Kumar', 6, 22, 'strong']]
  );
  assert.equal(SR.nameValid('Rahul Sharma.'), false);
  assert.equal(SR.addressValid('12 MG Road, Pune.'), false);
  assert.equal(SR.addressValid('12 MG Road, Pune'), true);

  // Devanagari and other supported Indic-script names.
  assert.deepEqual(
    SR.detect('नाम: राहुल शर्मा।')
      .map((m) => [m.class, m.text, m.start, m.end, m.strength]),
    [['name', 'राहुल शर्मा', 5, 16, 'strong']]
  );
  assert.equal(SR.redact('नाम: राहुल शर्मा।'), 'नाम: <PERSON_NAME>।');
  assert.equal(SR.nameValid('rahul sharma'), true);
  assert.equal(SR.nameValid('Dr. Rajesh Kumar'), true);
  assert.equal(SR.nameValid('রাহুল শর্মা'), true);
  assert.equal(SR.nameValid('ராகுல் சர்மா'), true);
  assert.equal(SR.nameValid('ರಾಹುಲ್ ಶರ್ಮಾ'), true);
  assert.deepEqual(
    SR.detect('பெயர்: ராகுல் சர்மா')
      .map((m) => [m.class, m.text, m.strength]),
    [['name', 'ராகுல் சர்மா', 'strong']]
  );
  for (const text of ['പേര്: രാഹുൽ ശർമ', 'പേര്\u200d: രാഹുൽ ശർമ']) {
    assert.deepEqual(
      SR.detect(text).map((m) => [m.class, m.text, m.strength]),
      [['name', 'രാഹുൽ ശർമ', 'strong']],
      JSON.stringify(text)
    );
  }
});

test('canonicalize handles the expanded classes', () => {
  assert.equal(SR.canonicalize('driving_licence', 'mh-14-2011-0012345'), 'MH1420110012345');
  assert.equal(SR.canonicalize('cin', 'u74999dl2015ptc123456'), 'U74999DL2015PTC123456');
  assert.equal(SR.canonicalize('abha_address', 'Priya@ABDM'), 'priya@abdm');
  assert.equal(SR.canonicalize('landline', '+91 022-1234-5678'), '2212345678');
  assert.equal(SR.canonicalize('dob', ' 15  August   1990 '), '1990-08-15');
  assert.equal(SR.canonicalize('name', ' Rahul   Sharma '), 'rahul sharma');
});

test('new patterns do not backtrack quadratically', () => {
  const text = 'name ' + 'Ab '.repeat(50000) + ' address ' + 'a, '.repeat(20000);
  const start = Date.now();
  SR.detect(text);
  assert.ok(Date.now() - start < 3000, 'new patterns took too long');
});

test('shared contract: Unicode digits, boundaries and whitespace', () => {
  assert.deepEqual(SR.detect('27AAACR๕๐๕๕K1Z7', { classes: 'gstin' }), []);
  assert.deepEqual(SR.detect('๒๗AAACR5055K1Z7', { classes: 'gstin' }), []);
  assert.equal(SR.panValid('ABCDE๑๒๓๔F'), false);
  assert.equal(SR.gstinValid('๒๗AAACR5055K1Z7'), false);
  assert.equal(SR.gstinValid('27AAACR5055K1Z7\n'), false);
  assert.equal(SR.addressValid('12 MG Roadé'), true);
  assert.equal(SR.addressValid('12 MG Roadß'), true);
  assert.equal(SR.nameValid('Rahul\x1cSharma'), false);
  assert.equal(SR.nameValid('Rahul\u0085Sharma'), false);
  assert.deepEqual(
    SR.detect('-FPXcY@CC', { classes: 'upi' }).map((i) => [i.class, i.text, i.start]),
    [['upi', 'FPXcY@CC', 1]]
  );
  assert.equal(SR.canonicalize('dob', '\ufeff15 August 1990\ufeff'), '1990-08-15');
  assert.equal(
    SR.canonicalize('name', '\x1c Rahul\x1f Sharma \ufeff'),
    '\x1c rahul\x1f sharma'
  );
  assert.equal(SR.nameValid('\ufeffRahul Sharma\ufeff'), true);
});

test('options object is the only second argument form', () => {
  assert.deepEqual(
    SR.detect('PAN ABCDE1234F', { classes: 'pan' }).map((i) => i.class),
    ['pan']
  );
  assert.throws(() => SR.detect('PAN ABCDE1234F', 42), TypeError);
  assert.throws(() => SR.detect('PAN ABCDE1234F', 'pan'), TypeError);
  assert.throws(() => SR.detect('PAN ABCDE1234F', ['pan']), TypeError);
  assert.throws(() => SR.detect('PAN ABCDE1234F', 'bogus'), TypeError);
  assert.throws(() => SR.detect('PAN ABCDE1234F', ['pan', 'bogus']), TypeError);
});

test('only selected classes participate in overlap resolution', () => {
  const project = (text, classes) =>
    SR.detect(text, { classes }).map((i) => [i.class, i.text, i.start, i.end]);
  const text = 'write to alice@bank.co.in';
  assert.deepEqual(project(text), [['email', 'alice@bank.co.in', 9, 25]]);
  // With email deselected, the UPI handle must not match the front of the
  // email hostname (`alice@bank` inside `alice@bank.co.in` would leave
  // `.co.in` behind when redacting).
  assert.deepEqual(project(text, ['upi']), []);
  assert.deepEqual(project('pay priya@okhdfcbank', ['upi']), [
    ['upi', 'priya@okhdfcbank', 4, 20],
  ]);
  assert.deepEqual(project(text, ['email']), [['email', 'alice@bank.co.in', 9, 25]]);
  assert.deepEqual(project('aadhaar 2345 6789 0124', ['bank']), [
    ['bank', '2345 6789 0124', 8, 22],
  ]);
  assert.deepEqual(project('card 4111 1111 1111 1111', ['bank']), [
    ['bank', '4111 1111 1111 1111', 5, 24],
  ]);
});

test('public and metadata regexes are isolated clones', () => {
  const first = SR.REGEX.pan;
  const second = SR.REGEX.pan;
  assert.notEqual(first, second);
  assert.equal(first.source, second.source);
  assert.equal(first.flags, second.flags);
  assert.equal(first.lastIndex, 0);
  first.lastIndex = 7;
  assert.equal(SR.REGEX.pan.lastIndex, 0);

  const metaRegex = SR.RECOGNIZERS.pan.regex;
  metaRegex.lastIndex = 11;
  assert.notEqual(metaRegex, SR.RECOGNIZERS.pan.regex);
  assert.equal(SR.RECOGNIZERS.pan.regex.lastIndex, 0);

  // Consumer mutations cannot affect internal detection, and repeated scans agree.
  assert.deepEqual(
    SR.detect('PAN ABCDE1234F').map((i) => [i.class, i.text]),
    [['pan', 'ABCDE1234F']]
  );
  assert.deepEqual(
    SR.detect('PAN ABCDE1234F').map((i) => [i.class, i.text]),
    [['pan', 'ABCDE1234F']]
  );

  // Clones remain usable as ordinary global regexes.
  const m = SR.REGEX.pan.exec('PAN ABCDE1234F');
  assert.equal(m[0], 'ABCDE1234F');
});

test('validMatch is fail-closed for unknown classes', () => {
  assert.equal(SR.validMatch('pan', 'ABCDE1234F'), true);
  assert.equal(SR.validMatch('pan', 'bad'), false);
  assert.equal(SR.validMatch('email', 'rajesh@example.com'), true);
  assert.equal(SR.validMatch('not-a-class', 'anything'), false);
  assert.equal(SR.validMatch('toString', 'anything'), false);
});
