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
    if (v.matches) {
      const actual = SR.detect(v.text).map((item) => ({
        class: item.dataClass,
        text: item.text,
        start: item.start,
        end: item.end,
        strength: item.strength,
        validated: item.validated,
        entity_type: item.entityType,
        category: item.category,
      }));
      assert.deepEqual(actual, v.matches, 'spans must match too');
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

// Phase 2 span-level API, redaction and structural validators.
test('detect and redact cover the expanded identifier classes', () => {
  const text = 'Passport No: A1234567, CIN U74999DL2015PTC123456, PIN 411001';
  const found = SR.detect(text);
  assert.deepEqual(
    found.map((item) => [item.dataClass, item.text, item.start, item.end]),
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
  assert.equal(SR.dobValid('15/08/1990'), true);
  assert.equal(SR.dobValid('29/02/1992'), true);
  assert.equal(SR.dobValid('29/02/1991'), false);
  assert.equal(SR.dobValid('15 August 1990'), true);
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
    SR.detect('address: 12 mg road, pune 411001').map((i) => [i.dataClass, i.text]),
    [['address', '12 mg road, pune'], ['pincode', '411001']]
  );
  assert.deepEqual(
    SR.detect('Address: Sector 4, Gurugram 122001').map((i) => [i.dataClass, i.text]),
    [['address', 'Sector 4, Gurugram'], ['pincode', '122001']]
  );
  assert.deepEqual(
    SR.detect('Address: House 22, Sector 15, Noida 201301').map((i) => [i.dataClass, i.text]),
    [['address', 'House 22, Sector 15, Noida'], ['pincode', '201301']]
  );
  assert.deepEqual(
    SR.detect('Address: 1st Cross, Indiranagar, Bengaluru 560038').map((i) => [i.dataClass, i.text]),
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
    const found = SR.detect(text).map((item) => item.dataClass);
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
    assert.deepEqual(bare.map((item) => [item.dataClass, item.strength]), [[klass, 'weak']]);
  }
  assert.equal(SR.detect('Passport No: A1234567')[0].strength, 'strong');
  assert.equal(SR.detect('Voter ID: ABC1234567')[0].strength, 'strong');
  assert.equal(SR.detect('TAN ABCD12345E')[0].strength, 'strong');
  assert.equal(SR.detect('LLPIN AAB-1234')[0].strength, 'strong');
  assert.equal(SR.detect('Driving Licence MH1420110012345')[0].strength, 'strong');
  assert.equal(SR.detect('CIN U74999DL2015PTC123456')[0].strength, 'strong');
});

test('name heuristic and numeric-run boundaries match Python', () => {
  assert.equal(SR.detect('naam rahul sharma').some((i) => i.dataClass === 'name'), false);
  assert.equal(SR.detect('Name: rahul sharma').some((i) => i.dataClass === 'name'), false);
  assert.deepEqual(
    SR.detect('phone 98765 43210').map((i) => [i.dataClass, i.strength]),
    [['mobile', 'strong']]
  );
  assert.deepEqual(
    SR.detect('phone +91 98765 43210').map((i) => [i.dataClass, i.strength]),
    [['mobile91', 'strong']]
  );
  assert.deepEqual(
    SR.detect('phone 987-654-3210').map((i) => [i.dataClass, i.strength]),
    [['mobile', 'strong']]
  );
  assert.equal(SR.detect('PIN 411001 2345').some((i) => i.dataClass === 'pincode'), false);
  assert.equal(SR.detect('DIN 01234567 89').some((i) => i.dataClass === 'din'), false);
});

test('canonicalize handles the expanded classes', () => {
  assert.equal(SR.canonicalize('driving_licence', 'mh-14-2011-0012345'), 'MH1420110012345');
  assert.equal(SR.canonicalize('cin', 'u74999dl2015ptc123456'), 'U74999DL2015PTC123456');
  assert.equal(SR.canonicalize('abha_address', 'Priya@ABDM'), 'priya@abdm');
  assert.equal(SR.canonicalize('landline', '+91 022-1234-5678'), '2212345678');
  assert.equal(SR.canonicalize('dob', ' 15  August   1990 '), '15 August 1990');
  assert.equal(SR.canonicalize('name', ' Rahul   Sharma '), 'rahul sharma');
});

test('new patterns do not backtrack quadratically', () => {
  const text = 'name ' + 'Ab '.repeat(50000) + ' address ' + 'a, '.repeat(20000);
  const start = Date.now();
  SR.detect(text);
  assert.ok(Date.now() - start < 3000, 'new patterns took too long');
});

test('shared contract: Unicode digits, boundaries and whitespace', () => {
  assert.deepEqual(SR.detect('27AAACR๕๐๕๕K1Z7', 'gstin'), []);
  assert.deepEqual(SR.detect('๒๗AAACR5055K1Z7', 'gstin'), []);
  assert.equal(SR.panValid('ABCDE๑๒๓๔F'), false);
  assert.equal(SR.gstinValid('๒๗AAACR5055K1Z7'), false);
  assert.equal(SR.gstinValid('27AAACR5055K1Z7\n'), false);
  assert.equal(SR.addressValid('12 MG Roadé'), true);
  assert.equal(SR.addressValid('12 MG Roadß'), true);
  assert.equal(SR.nameValid('Rahul\x1cSharma'), false);
  assert.equal(SR.nameValid('Rahul\u0085Sharma'), false);
  assert.deepEqual(
    SR.detect('-FPXcY@CC', 'upi').map((i) => [i.dataClass, i.text, i.start]),
    [['upi', 'FPXcY@CC', 1]]
  );
  assert.equal(SR.canonicalize('dob', '\ufeff15 August 1990\ufeff'), '15 August 1990');
  assert.equal(
    SR.canonicalize('name', '\x1c Rahul\x1f Sharma \ufeff'),
    '\x1c rahul\x1f sharma'
  );
  assert.equal(SR.nameValid('\ufeffRahul Sharma\ufeff'), true);
});

test('classes argument contract matches Python errors', () => {
  assert.deepEqual(
    SR.detect('PAN ABCDE1234F', 'pan').map((i) => i.dataClass),
    ['pan']
  );
  assert.throws(() => SR.detect('PAN ABCDE1234F', 42), TypeError);
  assert.throws(() => SR.detect('PAN ABCDE1234F', 'bogus'), /unknown identifier class/);
  assert.throws(() => SR.detect('PAN ABCDE1234F', ['pan', 'bogus']), /unknown identifier class/);
});
