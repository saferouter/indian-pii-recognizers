// Global date-of-birth recognizer tests. Mirrors tests/test_global_dob.py so
// the Python and JavaScript rule sets cannot drift apart silently.
import test from 'node:test';
import assert from 'node:assert/strict';
import SR, {
  canonicalize,
  configureDob,
  detect,
  dobConfig,
  dobDateValid,
  parseDateOfBirth,
  redact,
  resetDobConfig,
} from './index.js';
import { dobDisqualified, prepareDobCall } from './global/dob.js';

test.afterEach(() => resetDobConfig());

const dobMatches = (text, options) =>
  detect(text, options).filter((item) => item.class === 'dob');

// --- supported formats -----------------------------------------------------

test('all supported formats are recognised and canonicalised', () => {
  const cases = [
    ['DOB 25/12/1990', '25/12/1990', 'DD/MM/YYYY', '1990-12-25'],
    ['Date of birth: 12/25/1990', '12/25/1990', 'MM/DD/YYYY', '1990-12-25'],
    ['born 1990-12-25', '1990-12-25', 'YYYY-MM-DD', '1990-12-25'],
    ['DOB 1990/12/25', '1990/12/25', 'YYYY/MM/DD', '1990-12-25'],
    ['DOB 25-12-1990', '25-12-1990', 'DD-MM-YYYY', '1990-12-25'],
    ['DOB 12-25-1990', '12-25-1990', 'MM-DD-YYYY', '1990-12-25'],
    ['DOB 25.12.1990', '25.12.1990', 'DD.MM.YYYY', '1990-12-25'],
    ['DOB 1990.12.25', '1990.12.25', 'YYYY.MM.DD', '1990-12-25'],
    ['DOB 25 December 1990', '25 December 1990', 'DD Month YYYY', '1990-12-25'],
    ['DOB December 25, 1990', 'December 25, 1990', 'Month DD, YYYY', '1990-12-25'],
    ['DOB December 25 1990', 'December 25 1990', 'Month DD YYYY', '1990-12-25'],
    ['DOB 25-Dec-1990', '25-Dec-1990', 'DD-MMM-YYYY', '1990-12-25'],
    ['DOB Dec 25, 1990', 'Dec 25, 1990', 'MMM DD, YYYY', '1990-12-25'],
    ['DOB 25 Dec 1990', '25 Dec 1990', 'DD MMM YYYY', '1990-12-25'],
    ['DOB Dec 25 1990', 'Dec 25 1990', 'MMM DD YYYY', '1990-12-25'],
  ];
  for (const [text, original, format, canonical] of cases) {
    const found = dobMatches(text);
    assert.equal(found.length, 1, text);
    const match = found[0];
    assert.equal(match.text, original, text);
    assert.equal(match.original, original, text);
    assert.equal(match.date_format, format, text);
    assert.equal(match.date_ambiguous, false, text);
    assert.equal(match.canonical, canonical, text);
    assert.equal(match.validated, true, text);
  }
});

test('local-language month names are supported', () => {
  const cases = [
    ['DOB 25 décembre 1990', '1990-12-25'],
    ['DOB 25. Dezember 1990', '1990-12-25'],
    ['DOB 25 gennaio 1990', '1990-01-25'],
    ['DOB 25 agosto 1990', '1990-08-25'],
    ['DOB 25 दिसंबर 1990', '1990-12-25'],
    ['DOB 25 grudnia 1990', '1990-12-25'],
    ['DOB 25 maart 1990', '1990-03-25'],
  ];
  for (const [text, canonical] of cases) {
    const found = dobMatches(text);
    assert.equal(found.length, 1, text);
    assert.equal(found[0].canonical, canonical, text);
    assert.equal(found[0].date_format, 'DD Month YYYY', text);
  }
});

test('year-first dates with an invalid month fall back to YYYY-DD-MM', () => {
  const found = dobMatches('DOB 1990/25/12');
  assert.equal(found.length, 1);
  assert.equal(found[0].canonical, '1990-12-25');
  assert.equal(found[0].date_format, 'YYYY/DD/MM');
  assert.equal(found[0].date_ambiguous, false);
});

// --- ambiguity -------------------------------------------------------------

test('ambiguous day/month ordering keeps no canonical value', () => {
  const found = dobMatches('DOB 04/05/1990');
  assert.equal(found.length, 1);
  const match = found[0];
  assert.equal(match.text, '04/05/1990');
  assert.equal(match.original, '04/05/1990');
  assert.equal(match.canonical, null);
  assert.equal(match.date_ambiguous, true);
  assert.equal(match.date_format, 'DD/MM/YYYY|MM/DD/YYYY');
  assert.equal(match.strength, 'strong');
  assert.equal(redact('DOB 04/05/1990'), 'DOB <DATE_OF_BIRTH>');
  assert.equal(canonicalize('dob', '04/05/1990'), null);
});

test('equal day and month is unambiguous', () => {
  const match = dobMatches('DOB 05/05/1990')[0];
  assert.equal(match.canonical, '1990-05-05');
  assert.equal(match.date_ambiguous, false);
  assert.equal(match.date_format, 'DD/MM/YYYY');
});

test('values over 12 resolve the ordering', () => {
  assert.equal(dobMatches('DOB 13/05/1990')[0].canonical, '1990-05-13');
  assert.equal(dobMatches('DOB 13/05/1990')[0].date_format, 'DD/MM/YYYY');
  assert.equal(dobMatches('DOB 05/13/1990')[0].canonical, '1990-05-13');
  assert.equal(dobMatches('DOB 05/13/1990')[0].date_format, 'MM/DD/YYYY');
});

test('configuration pins the day-first or month-first reading', () => {
  configureDob({ dayFirst: true });
  const dayFirst = dobMatches('DOB 04/05/1990')[0];
  assert.equal(dayFirst.canonical, '1990-05-04');
  assert.equal(dayFirst.date_format, 'DD/MM/YYYY');
  assert.equal(dayFirst.date_ambiguous, false);

  configureDob({ dayFirst: false });
  const monthFirst = dobMatches('DOB 04/05/1990')[0];
  assert.equal(monthFirst.canonical, '1990-04-05');
  assert.equal(monthFirst.date_format, 'MM/DD/YYYY');
  assert.equal(monthFirst.date_ambiguous, false);

  resetDobConfig();
  assert.equal(dobConfig().dayFirst, null);
  assert.equal(dobMatches('DOB 04/05/1990')[0].date_ambiguous, true);
});

// --- calendar validation ---------------------------------------------------

test('leap years and month lengths are validated', () => {
  assert.equal(dobDateValid('29/02/1992'), true);
  assert.equal(dobDateValid('29/02/2000'), true);
  assert.equal(dobDateValid('29/02/1991'), false);
  assert.equal(dobDateValid('29/02/1900'), false);
  assert.equal(dobMatches('DOB 29/02/1992').length, 1);
  assert.equal(dobMatches('DOB 29/02/1991').length, 0);
  assert.equal(dobMatches('DOB 29/02/1900').length, 0);
  for (const invalid of ['31/02/1990', '31/04/1990', '32/12/1990', '00/13/1990']) {
    assert.equal(dobMatches(`DOB ${invalid}`).length, 0, invalid);
    assert.equal(dobDateValid(invalid), false, invalid);
  }
});

test('two-digit years and missing years are not matched', () => {
  for (const text of [
    'DOB 25/12/90', 'DOB 25/12', 'DOB 25 December', 'DOB Dec 25',
    'DOB 25-Dec-90', 'DOB 12/90', 'DOB 1990',
  ]) {
    assert.equal(dobMatches(text).length, 0, text);
  }
});

test('future dates are rejected unless allowed', () => {
  configureDob({ now: { year: 2026, month: 12, day: 26 } });
  assert.equal(dobMatches('DOB 15/08/2030').length, 0);
  assert.equal(dobDateValid('15/08/2030'), false);
  assert.equal(dobMatches('DOB 15/08/2020').length, 1);
  assert.equal(dobMatches('DOB 15/08/1899').length, 1, 'historical dates stay valid');

  configureDob({ now: { year: 2026, month: 12, day: 26 }, allowFuture: true });
  assert.equal(dobMatches('DOB 15/08/2030').length, 1);
});

test('age plausibility is opt-in and configurable', () => {
  configureDob({ now: { year: 2026, month: 12, day: 26 }, minAge: 18, maxAge: 100 });
  assert.equal(dobMatches('DOB 15/08/1990').length, 1, 'age 36 is plausible');
  assert.equal(dobMatches('DOB 15/08/2010').length, 0, 'age 16 is too young');
  assert.equal(dobMatches('DOB 15/08/1900').length, 0, 'age 126 is too old');
  // Ambiguous dates stay ambiguous while plausibility applies to both readings.
  const ambiguous = dobMatches('DOB 04/05/2000')[0];
  assert.equal(ambiguous.date_ambiguous, true);
  assert.equal(ambiguous.canonical, null);
  configureDob({ now: { year: 2026, month: 12, day: 26 }, minAge: 18 });
  assert.equal(dobMatches('DOB 04/05/2010').length, 0, 'both readings under 18');
});

// --- context ---------------------------------------------------------------

test('a bare valid date is never reported as a DOB', () => {
  for (const text of ['25/12/1990', '1990-12-25', '25 December 1990']) {
    assert.equal(detect(text).length, 0, text);
    assert.equal(detect(text, { classes: ['dob'] }).length, 0, text);
  }
});

test('explicit and generic labels control strength', () => {
  assert.equal(dobMatches('DOB 25/12/1990')[0].strength, 'strong');
  assert.equal(dobMatches('D.O.B. 25/12/1990')[0].strength, 'strong');
  assert.equal(dobMatches('Date of birth 25/12/1990')[0].strength, 'strong');
  assert.equal(dobMatches('Birth date: 25/12/1990')[0].strength, 'strong');
  assert.equal(dobMatches('janm tithi 15 August 1990')[0].strength, 'strong');
  assert.equal(dobMatches('जन्म तिथि: 15/08/1990')[0].strength, 'strong');
  assert.equal(dobMatches('born 25/12/1990')[0].strength, 'weak');
  assert.equal(dobMatches('जन्म २५/१२/१९९०')[0].strength, 'weak');
});

test('transactional labels do not produce DOB matches', () => {
  for (const text of [
    'Invoice date: 25/12/1990',
    'Transaction date: 25/12/1990',
    'Booking date 25/12/1990',
    'Expiry 25/12/1990',
    'Expiry date: 25/12/1990',
    'Valid until 25/12/1990',
    'Issued on 25/12/1990',
    'Appointment date 25/12/1990',
    'Order date: 25/12/1990',
    'Employment date 25/12/1990',
  ]) {
    assert.equal(dobMatches(text).length, 0, text);
  }
});

test('a negative label closer than the DOB label suppresses the date', () => {
  const found = detect('DOB: 25/12/1990. Expiry date: 04/05/1990');
  assert.deepEqual(found.map((item) => item.text), ['25/12/1990']);
  assert.deepEqual(detect('Invoice date: 01/01/1990. DOB: 25/12/1990').map((item) => item.text), ['25/12/1990']);
});

// --- repeated identical dates ----------------------------------------------

test('repeated identical dates are associated with their own label', () => {
  // window.indexOf-based association used to attribute the wrong occurrence,
  // disqualifying the labelled date or keeping the transactional one.
  const first = 'DOB: 01/02/1990; Invoice date: 01/02/1990';
  const firstFound = dobMatches(first);
  assert.equal(firstFound.length, 1, first);
  assert.equal(firstFound[0].start, first.indexOf('01/02/1990'));
  assert.equal(firstFound[0].text, '01/02/1990');
  assert.equal(firstFound[0].strength, 'strong');
  assert.equal(firstFound[0].date_ambiguous, true);
  assert.equal(firstFound[0].canonical, null);

  const second = 'Invoice date: 01/02/1990; DOB: 01/02/1990';
  const secondFound = dobMatches(second);
  assert.equal(secondFound.length, 1, second);
  assert.equal(secondFound[0].start, second.lastIndexOf('01/02/1990'));
  assert.equal(secondFound[0].strength, 'strong');

  const expiry = 'DOB: 01/02/1990; Expiry date: 01/02/1990';
  const expiryFound = dobMatches(expiry);
  assert.equal(expiryFound.length, 1, expiry);
  assert.equal(expiryFound[0].start, expiry.indexOf('01/02/1990'));
  assert.equal(redact(expiry), 'DOB: <DATE_OF_BIRTH>; Expiry date: 01/02/1990');
});

// --- strength is label-specific ---------------------------------------------

test('strength follows the label of the specific date, not the window', () => {
  const cases = [
    // [text, expected strengths]
    ['Date of birth: 13/05/1990; born 15/08/1990', ['strong', 'weak']],
    ['Born 13/05/1990; DOB 15/08/1990', ['weak', 'strong']],
    ['DOB: 13/05/1990. Born 15/08/1990', ['strong', 'weak']],
    ['जन्म 13/05/1990; जन्म तिथि 15/08/1990', ['weak', 'strong']],
  ];
  for (const [text, expected] of cases) {
    const found = dobMatches(text);
    assert.equal(found.length, 2, text);
    assert.deepEqual(found.map((item) => item.strength), expected, text);
  }
});

// --- configuration isolation -------------------------------------------------

test('per-call recognizer options override the module configuration only for that call', () => {
  const dayFirst = dobMatches('DOB 04/05/1990', {
    recognizerOptions: { dob: { dayFirst: true } },
  })[0];
  assert.equal(dayFirst.canonical, '1990-05-04');
  assert.equal(dayFirst.date_format, 'DD/MM/YYYY');
  assert.equal(dayFirst.date_ambiguous, false);

  const monthFirst = dobMatches('DOB 04/05/1990', {
    recognizerOptions: { dob: { dayFirst: false } },
  })[0];
  assert.equal(monthFirst.canonical, '1990-04-05');
  assert.equal(monthFirst.date_format, 'MM/DD/YYYY');

  // The alias is accepted as the options key too.
  assert.equal(
    dobMatches('DOB 04/05/1990', {
      recognizerOptions: { date_of_birth: { dayFirst: true } },
    })[0].canonical,
    '1990-05-04',
  );

  // Without per-call options the ambiguous default is untouched.
  const untouched = dobMatches('DOB 04/05/1990')[0];
  assert.equal(untouched.canonical, null);
  assert.equal(untouched.date_ambiguous, true);
  assert.equal(dobConfig().dayFirst, null);
});

test('per-call options take precedence over configureDob and do not leak', () => {
  configureDob({ dayFirst: true });
  assert.equal(dobMatches('DOB 04/05/1990')[0].canonical, '1990-05-04');
  assert.equal(
    dobMatches('DOB 04/05/1990', { recognizerOptions: { dob: { dayFirst: false } } })[0].canonical,
    '1990-04-05',
  );
  // The module-wide configuration is unchanged by the per-call override.
  assert.equal(dobConfig().dayFirst, true);
  assert.equal(dobMatches('DOB 04/05/1990')[0].canonical, '1990-05-04');
});

test('age-bound configuration is isolated per call', () => {
  const now = { year: 2026, month: 12, day: 26 };
  configureDob({ now, minAge: 18, maxAge: 100 });
  assert.equal(dobMatches('DOB 15/08/2010').length, 0, 'age 16 rejected by module config');
  assert.equal(
    dobMatches('DOB 15/08/2010', { recognizerOptions: { dob: { minAge: null, maxAge: null } } }).length,
    1,
    'per-call bounds lifted',
  );
  assert.equal(dobMatches('DOB 15/08/2010').length, 0, 'module config untouched');

  // Two calls with different per-call bounds never influence each other.
  const restricted = () => dobMatches('DOB 15/08/2010', { recognizerOptions: { dob: { minAge: 18, maxAge: 100 } } });
  const unrestricted = () => dobMatches('DOB 15/08/2010', { recognizerOptions: { dob: { minAge: null, maxAge: null } } });
  for (let round = 0; round < 2; round += 1) {
    assert.equal(restricted().length, 0, `round ${round}`);
    assert.equal(unrestricted().length, 1, `round ${round}`);
  }
});

test('recognizer options are validated', () => {
  assert.throws(() => detect('DOB 25/12/1990', { recognizerOptions: { dob: { nope: 1 } } }), TypeError);
  assert.throws(() => detect('DOB 25/12/1990', { recognizerOptions: { notARecognizer: {} } }), /unknown recognizer/);
  assert.throws(() => detect('DOB 25/12/1990', { recognizerOptions: { dob: 'nope' } }), TypeError);
});

test('the module configuration is replaced atomically', () => {
  // configureDob binds a freshly constructed frozen mapping instead of
  // mutating the shared configuration in place, so references held by
  // in-flight callers keep their original view.
  const before = dobConfig();
  assert.equal(before.dayFirst, null);
  configureDob({ dayFirst: true });
  assert.equal(before.dayFirst, null);
  assert.equal(dobConfig().dayFirst, true);
  assert.notEqual(dobConfig(), before);
  resetDobConfig();
  assert.equal(before.dayFirst, null);
  assert.equal(dobConfig().dayFirst, null);
});

test('boolean age bounds are rejected', () => {
  for (const key of ['minAge', 'maxAge']) {
    for (const value of [true, false]) {
      assert.throws(() => configureDob({ [key]: value }), TypeError, `${key}=${value}`);
    }
  }
  assert.throws(
    () => detect('DOB 25/12/1990', { recognizerOptions: { dob: { minAge: true } } }),
    TypeError,
  );
});

test('the effective configuration is snapshotted once per call', () => {
  configureDob({ dayFirst: true, minAge: 21 });
  const snapshot = prepareDobCall({ maxAge: 80 });
  assert.deepEqual(snapshot, {
    dayFirst: true,
    allowFuture: false,
    minAge: 21,
    maxAge: 80,
    now: null,
  });
  // The snapshot is detached from later module-wide changes.
  configureDob({ dayFirst: false });
  assert.equal(snapshot.dayFirst, true);
});

test('disqualification needs the engine match context', () => {
  // Legacy/direct calls without position information cannot attribute the
  // date to a label and stay fail-open (the engine always supplies context).
  assert.equal(dobDisqualified('25/12/1990', 'Invoice date: 25/12/1990'), false);
});

// --- unicode digits and offsets -------------------------------------------

test('Unicode digits are matched on normalised text with original offsets', () => {
  const text = 'जन्म तिथि १५/०८/१९९०';
  const found = detect(text);
  assert.deepEqual(found.map((item) => item.class), ['dob']);
  const match = found[0];
  assert.equal(match.text, '15/08/1990');
  assert.equal(match.original, '15/08/1990');
  assert.equal(match.canonical, '1990-08-15');
  // Devanagari digits are 1:1, so the span still slices the source text.
  assert.equal(match.start, 10);
  assert.equal(match.end, 20);
  assert.equal(text.slice(match.start, match.end), '१५/०८/१९९०');
});

test('source text is preserved: detection never modifies it', () => {
  const text = 'DOB: 25/12/1990; PAN ABCDE1234F';
  const found = detect(text);
  assert.deepEqual(
    found.map((item) => [item.class, item.start, item.end, item.text]),
    [['dob', 5, 15, '25/12/1990'], ['pan', 21, 31, 'ABCDE1234F']],
  );
  assert.equal(redact(text), 'DOB: <DATE_OF_BIRTH>; PAN <PAN>');
});

// --- parse helper and metadata --------------------------------------------

test('parseDateOfBirth exposes structured interpretations', () => {
  assert.deepEqual(parseDateOfBirth('25/12/1990'), {
    year: 1990,
    day: 25,
    month: 12,
    first: 25,
    second: 12,
    ambiguous: false,
    yearFirst: false,
    format: 'DD/MM/YYYY',
  });
  const ambiguous = parseDateOfBirth('04/05/1990');
  assert.equal(ambiguous.ambiguous, true);
  assert.equal(ambiguous.day, null);
  assert.equal(ambiguous.month, null);
  assert.equal(parseDateOfBirth('25/12/90'), null);
  assert.equal(parseDateOfBirth('31/02/1990'), null);
  assert.equal(dobDateValid('15/08/1990'), true);
});

test('recognizer metadata and India removal', () => {
  const meta = SR.getRecognizer('dob');
  assert.equal(meta.entity_type, 'DATE_OF_BIRTH');
  assert.equal(meta.category, 'personal');
  assert.equal(meta.region, 'GLOBAL');
  assert.deepEqual(meta.countries, []);
  assert.equal(meta.sensitivity, 'high');
  assert.equal(meta.context_required, true);
  assert.equal(meta.checksum_validated, false);
  assert.deepEqual(meta.aliases, ['date_of_birth']);
  assert.equal(SR.PLACEHOLDERS.dob, '<DATE_OF_BIRTH>');
  assert.ok(!SR.getRecognizers({ regions: ['IN'], includeGlobal: false }).some((item) => item.id === 'dob'));
});
