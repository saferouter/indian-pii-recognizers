// Unified API contract tests for the JavaScript package. Mirrors
// tests/test_api.py so filtering, metadata, aliases and error semantics
// cannot drift between the Python and JavaScript entry points.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import SR, {
  TAXONOMY,
  canonicalize,
  countMatches,
  detect,
  getRecognizer,
  getRecognizers,
  knownCountries,
  knownRegions,
  redact,
  registerRecognizer,
} from './index.js';

const REGIONS = ['GLOBAL', 'IN', 'US', 'SG', 'EU'];
const ids = (items) => items.map((item) => item.id);
const classes = (items) => items.map((item) => item.class);
const taxonomy = JSON.parse(
  fs.readFileSync(new URL('../shared/taxonomy.json', import.meta.url), 'utf8')
);

test('registry shape and metadata match the shared taxonomy', () => {
  const live = getRecognizers();
  assert.equal(live.length, 53);
  assert.deepEqual(knownRegions(), REGIONS);
  assert.deepEqual(knownCountries(), [
    'BE', 'DE', 'ES', 'FI', 'FR', 'IN', 'IT', 'NL', 'PL', 'PT', 'SE', 'SG', 'US',
  ]);
  assert.deepEqual(
    live.map((item) => item.id).sort(),
    TAXONOMY.recognizers.map((item) => item.id).sort()
  );
  assert.deepEqual(live, TAXONOMY.recognizers);
  assert.deepEqual(TAXONOMY.regions, REGIONS);
  const counts = {};
  for (const item of live) counts[item.region] = (counts[item.region] || 0) + 1;
  assert.deepEqual(counts, { GLOBAL: 5, IN: 23, US: 8, SG: 6, EU: 11 });
  assert.deepEqual(
    live.map((item) => item.priority),
    live.map((item) => item.priority).slice().sort((a, b) => a - b),
    'getRecognizers returns recognizers in priority order'
  );
  const fields = [
    'id', 'entity_type', 'category', 'region', 'countries', 'sensitivity',
    'context_required', 'checksum_validated', 'requires_at',
    'is_business_identifier', 'aliases', 'placeholder', 'description', 'priority',
  ];
  for (const item of live) {
    assert.deepEqual(Object.keys(item), fields);
    assert.ok(item.description);
    assert.match(item.placeholder, /^<[A-Z][A-Z0-9_]*>$/);
    if (item.region === 'GLOBAL') {
      if (item.id === 'iban') {
        assert.ok(item.countries.includes('DE'));
        assert.ok(item.countries.includes('FR'));
      } else {
        assert.deepEqual(item.countries, []);
      }
    } else {
      assert.ok(item.countries.length > 0);
      for (const country of item.countries) assert.ok(knownCountries().includes(country));
    }
  }
});

test('region, country and class filters compose', () => {
  const n = (options) => getRecognizers(options).length;
  assert.equal(n(), 53);
  assert.equal(n({ regions: ['IN'] }), 23 + 5);
  assert.equal(n({ regions: ['IN'], includeGlobal: false }), 23);
  assert.equal(n({ regions: ['US'] }), 8 + 5);
  assert.equal(n({ countries: ['US'] }), 8 + 5);
  assert.equal(n({ regions: ['SG'] }), 6 + 5);
  assert.equal(n({ countries: ['SG'] }), 6 + 5);
  assert.equal(n({ regions: ['EU'] }), 11 + 5);
  assert.equal(n({ regions: ['EU'], includeGlobal: false }), 11);
  assert.equal(n({ countries: ['DE'] }), 1 + 5);
  assert.equal(n({ countries: ['DE'], includeGlobal: false }), 1);
  assert.equal(n({ countries: ['DE', 'FR'] }), 2 + 5);
  assert.equal(n({ countries: ['IN', 'US'] }), 23 + 8 + 5);
  // Region and country filters are a union, not an intersection.
  assert.equal(n({ regions: ['IN'], countries: ['DE'] }), 23 + 1 + 5);
  assert.equal(n({ regions: ['IN'], countries: ['DE'], includeGlobal: false }), 24);
  // Class filters intersect the selected scope and resolve aliases.
  assert.deepEqual(ids(getRecognizers({ classes: ['pan'] })), ['pan']);
  assert.deepEqual(ids(getRecognizers({ classes: ['creditcard'] })), ['credit_card']);
  assert.deepEqual(ids(getRecognizers({ classes: ['email'] })), ['email']);
  assert.deepEqual(
    ids(getRecognizers({ regions: ['IN'], classes: ['pan', 'email'] })),
    ['email', 'pan']
  );
  assert.deepEqual(
    ids(getRecognizers({ regions: ['IN'], classes: ['pan', 'ssn'] })),
    ['pan']
  );
  assert.deepEqual(
    ids(getRecognizers({ regions: ['EU'], classes: ['steuer_id', 'nir'] })),
    ['nir', 'steuer_id']
  );
  assert.deepEqual(
    ids(getRecognizers({ countries: ['US'], classes: ['ssn', 'us_phone'] })),
    ['ssn', 'us_phone']
  );
});

test('empty selections select nothing from their dimension', () => {
  assert.deepEqual(getRecognizers({ classes: [] }), []);
  assert.deepEqual(detect('mail a@example.com PAN ABCDE1234F', { classes: [] }), []);
  assert.deepEqual(ids(getRecognizers({ regions: [] })), ['email', 'credit_card', 'iban', 'dob', 'phone']);
  assert.deepEqual(getRecognizers({ regions: [], includeGlobal: false }), []);
  assert.deepEqual(ids(getRecognizers({ countries: [] })), ['email', 'credit_card', 'iban', 'dob', 'phone']);
  assert.deepEqual(getRecognizers({ countries: [], includeGlobal: false }), []);
  assert.deepEqual(getRecognizers({ regions: [], countries: [], includeGlobal: false }), []);
  assert.deepEqual(classes(detect('mail a@example.com', { regions: [] })), ['email']);
  assert.deepEqual(detect('mail a@example.com', { regions: [], includeGlobal: false }), []);
});

test('string filters and camelCase option', () => {
  assert.equal(getRecognizers({ regions: 'IN' }).length, 28);
  assert.equal(getRecognizers({ countries: 'DE' }).length, 6);
  assert.deepEqual(ids(getRecognizers({ classes: 'pan' })), ['pan']);
  assert.deepEqual(ids(getRecognizers({ classes: 'creditcard' })), ['credit_card']);
  assert.equal(getRecognizers({ countries: ['DE'], includeGlobal: false }).length, 1);
  assert.equal(getRecognizers({ regions: 'IN', includeGlobal: false }).length, 23);
  assert.deepEqual(
    classes(detect('mail a@example.com', { regions: 'IN', includeGlobal: false })),
    []
  );
  // The legacy positional class filter was removed: only the options
  // object is accepted as the second argument.
  assert.deepEqual(classes(detect('PAN ABCDE1234F', { classes: 'pan' })), ['pan']);
  assert.deepEqual(classes(detect('PAN ABCDE1234F', { classes: new Set(['pan']) })), ['pan']);
  assert.throws(() => detect('PAN ABCDE1234F', 'pan'), TypeError);
  assert.throws(() => detect('PAN ABCDE1234F', ['pan']), TypeError);
});

test('invalid filters and options fail loudly', () => {
  assert.throws(() => getRecognizers({ regions: ['XX'] }), /unknown region/);
  assert.throws(() => getRecognizers({ countries: ['XX'] }), /unknown country/);
  assert.throws(() => getRecognizers({ countries: ['EU'] }), /unknown country/);
  assert.throws(() => detect('PAN ABCDE1234F', { classes: ['bogus'] }), /unknown identifier class/);
  assert.throws(() => detect('PAN ABCDE1234F', { classes: 42 }), TypeError);
  assert.throws(() => detect('PAN ABCDE1234F', { unknown: true }), /unknown option/);
  assert.throws(
    () => getRecognizers({ includeGlobal: false, include_global: false }),
    /includeGlobal/
  );
  assert.throws(() => redact('PAN ABCDE1234F', { classes: ['pan'] }, { classes: ['pan'] }), /twice/);
  assert.throws(() => registerRecognizer(null), TypeError);
  assert.throws(
    () => registerRecognizer({ id: 'email', region: 'GLOBAL', category: 'contact', regex: /x/ }),
    /duplicate recognizer id/
  );
  assert.equal(getRecognizers().length, 53);
});

test('result contract has no legacy attribute aliases', () => {
  const found = detect('PAN ABCDE1234F', { regions: ['IN'] });
  assert.equal(found.length, 1);
  const match = found[0];
  assert.deepEqual(Object.keys(match), [
    'class', 'entity_type', 'category', 'region', 'countries',
    'start', 'end', 'text', 'strength', 'validated', 'canonical', 'placeholder',
  ]);
  assert.equal(match.class, 'pan');
  assert.equal(match.entity_type, 'IN_PAN');
  assert.equal(match.category, 'tax_business');
  assert.equal(match.region, 'IN');
  assert.deepEqual(match.countries, ['IN']);
  assert.equal(match.start, 4);
  assert.equal(match.end, 14);
  assert.equal(match.text, 'ABCDE1234F');
  assert.equal(match.strength, 'strong');
  assert.equal(match.validated, false);
  assert.equal(match.canonical, 'ABCDE1234F');
  assert.equal(match.placeholder, '<PAN>');

  assert.deepEqual(classes(detect('card 4111 1111 1111 1111', { classes: ['creditcard'] })), ['credit_card']);
  assert.deepEqual(
    countMatches('card 4111 1111 1111 1111', { classes: 'creditcard' }).counts,
    { credit_card: 1 }
  );
  assert.equal(redact('card 4111 1111 1111 1111', { classes: 'creditcard' }), 'card <CREDIT_CARD>');
  assert.equal(canonicalize('creditcard', '4111 1111 1111 1111'), '4111111111111111');
  assert.equal(canonicalize('credit_card', '4111 1111 1111 1111'), '4111111111111111');
  assert.equal(getRecognizer('creditcard').id, 'credit_card');
  assert.throws(() => canonicalize('not_a_class', 'x'), /unknown identifier class/);
  assert.throws(() => getRecognizer('not_a_class'), /unknown identifier class/);
});

test('validation, strength and canonicalisation stay distinct', () => {
  const validChecksum = detect('aadhaar 2345 6789 0124', { countries: ['IN'] })[0];
  assert.equal(validChecksum.validated, true);
  assert.equal(validChecksum.strength, 'strong');
  const structuralStrong = detect('PAN ABCPJ1234F', { countries: ['IN'] })[0];
  assert.equal(structuralStrong.validated, false);
  assert.equal(structuralStrong.strength, 'strong');
  const weak = detect('123456789012', { countries: ['IN'], includeGlobal: false })[0];
  assert.equal(weak.class, 'bank');
  assert.equal(weak.strength, 'weak');
  assert.equal(weak.validated, false);
  const routing = detect('routing 021000021', { countries: ['US'] })[0];
  assert.equal(routing.class, 'us_routing_number');
  assert.equal(routing.validated, true);
  assert.equal(routing.strength, 'strong');
  assert.equal(canonicalize('iban', 'de89 3704 0044 0532 0130 00'), 'DE89370400440532013000');
  assert.equal(canonicalize('sg_phone', '+65 8123 4567'), '81234567');
  assert.equal(canonicalize('us_passport', 'c12345678'), 'C12345678');
  assert.equal(canonicalize('national_register_number', ' 85073003328 '), '85073003328');
});

test('counts use the shared snake_case contract', () => {
  const result = countMatches('Mail a@example.com, PAN ABCDE1234F, SSN 123-45-6789', { regions: ['IN'] });
  assert.deepEqual(result.counts, { email: 1, pan: 1, bank: 1 });
  assert.deepEqual(result.strong_counts, { email: 1, pan: 1 });
  assert.equal(result.total, 3);
  assert.equal(result.strong_total, 2);
  assert.deepEqual(
    Object.keys(result).sort(),
    ['counts', 'strong_counts', 'strong_total', 'total']
  );
  assert.deepEqual(countMatches('', { classes: [] }), {
    counts: {}, total: 0, strong_counts: {}, strong_total: 0,
  });
});

test('redaction modes and filters', () => {
  const text = 'Mail a@example.com, PAN ABCDE1234F, SSN 123-45-6789';
  assert.equal(redact(text, { regions: ['IN'] }), 'Mail <EMAIL_ADDRESS>, PAN <PAN>, SSN <BANK_ACCOUNT>');
  assert.equal(redact(text, { regions: ['US'] }), 'Mail <EMAIL_ADDRESS>, PAN ABCDE1234F, SSN <US_SSN>');
  assert.equal(redact(text, '[X]', { regions: ['IN'] }), 'Mail [X], PAN [X], SSN [X]');
  assert.equal(
    redact(text, { email: '[E]', pan: '[P]' }, { regions: ['IN'] }),
    'Mail [E], PAN [P], SSN <masked>'
  );
  assert.equal(
    redact(text, { regions: ['IN'], classes: ['pan'] }),
    'Mail a@example.com, PAN <PAN>, SSN 123-45-6789'
  );
  assert.equal(redact('', { regions: ['IN'] }), '');
  assert.equal(redact('nothing', { regions: ['IN'] }), 'nothing');
  assert.equal(
    redact('PAN ABCDE1234F', { regions: ['IN'], includeGlobal: false }),
    'PAN <PAN>'
  );
});

test('astral offsets stay UTF-16 code units and text normalises', () => {
  const text = '🙂 aadhaar २३४५ ६७८९ ०१२४ and 123';
  const found = detect(text, { countries: ['IN'], classes: ['aadhaar'] });
  assert.equal(found.length, 1);
  assert.equal(found[0].start, 11);
  assert.equal(found[0].end, 25);
  assert.equal(text.slice(found[0].start, found[0].end), '२३४५ ६७८९ ०१२४');
  assert.equal(found[0].text, '2345 6789 0124');
  assert.deepEqual(detect('', { classes: ['pan'] }), []);
  assert.deepEqual(detect(null, { classes: ['pan'] }), []);
});
