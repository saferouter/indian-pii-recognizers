// Global date-of-birth recognizer.
//
// DOB is not country-specific, but date ordering, separators and labels are.
// This recognizer therefore:
// - matches the supported date shapes and validates them as real calendar
//   dates (month lengths and leap years) without assuming DD/MM or MM/DD;
// - requires DOB context (DOB, Date of Birth, Born, जन्म तिथि, ...) so a
//   bare valid date is never reported as a date of birth;
// - keeps genuinely ambiguous dates (e.g. 04/05/1990) un-canonicalised: the
//   original text is preserved and `date_ambiguous` is reported instead of
//   inventing a canonical value;
// - lets callers pin a day-first/month-first reading and add documented age
//   plausibility bounds through configureDob() (module-wide defaults) or
//   per call via `detect(text, { recognizerOptions: { dob: {...} } })`
//   instead of silently imposing one global convention.
//
// Date-specific result metadata (added by the engine via `resultExtras`):
//   original        the matched (digit-normalised) source text
//   date_format     the recognised format label, e.g. "DD/MM/YYYY";
//                   "DD/MM/YYYY|MM/DD/YYYY" when the ordering is ambiguous
//   date_ambiguous  true when day/month ordering cannot be resolved

import { collapseWhitespace } from '../core/normalization.js';
import { hasKeywordMatch } from '../core/context.js';
import { registerRecognizer } from '../registry/registry.js';

// Shared whitespace class (mirrors core/normalization.js / PARITY.md).
const WS_INNER = ' \\t\\n\\r\\f\\v\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff';
const WS = `[${WS_INNER}]`;
// Numeric date separators plus the separators allowed around month names.
const DATE_SEP = `[${WS_INNER}.\\-]`;
// Token boundary class for date tokens: digits plus the letters of every
// supported month-name script (Latin + Latin Extended + Devanagari).
const BOUNDARY = '0-9A-Za-z\\u00c0-\\u024f\\u1e00-\\u1eff\\u0900-\\u097f';

const MONTHS = {
  // English full and abbreviated names.
  january: 1, february: 2, march: 3, april: 4, may: 5, june: 6, july: 7,
  august: 8, september: 9, october: 10, november: 11, december: 12,
  jan: 1, feb: 2, mar: 3, apr: 4, jun: 6, jul: 7, aug: 8, sep: 9, sept: 9,
  oct: 10, nov: 11, dec: 12,
  // Hindi (Devanagari) month names.
  'जनवरी': 1, 'फरवरी': 2, 'फ़रवरी': 2, 'मार्च': 3, 'अप्रैल': 4, 'मई': 5,
  'जून': 6, 'जुलाई': 7, 'अगस्त': 8, 'सितंबर': 9, 'सितम्बर': 9,
  'अक्टूबर': 10, 'अक्तूबर': 10, 'नवंबर': 11, 'नवम्बर': 11,
  'दिसंबर': 12, 'दिसम्बर': 12,
  // German.
  januar: 1, februar: 2, 'märz': 3, mai: 5, juni: 6, juli: 7, oktober: 10,
  dezember: 12, 'mär': 3, okt: 10, dez: 12,
  // French.
  janvier: 1, 'février': 2, avril: 4, juin: 6, juillet: 7, mars: 3,
  'août': 8, septembre: 9, octobre: 10, 'décembre': 12,
  janv: 1, 'févr': 2, avr: 4, juil: 7, 'déc': 12,
  // Spanish.
  enero: 1, febrero: 2, marzo: 3, abril: 4, mayo: 5, junio: 6, julio: 7,
  agosto: 8, septiembre: 9, octubre: 10, noviembre: 11, diciembre: 12,
  ene: 1, abr: 4,
  // Italian.
  gennaio: 1, febbraio: 2, marzo: 3, aprile: 4, maggio: 5, giugno: 6,
  luglio: 7, agosto: 8, settembre: 9, ottobre: 10, novembre: 11,
  dicembre: 12, gen: 1,
  // Portuguese.
  janeiro: 1, fevereiro: 2, 'março': 3, abril: 4, maio: 5, junho: 6,
  julho: 7, agosto: 8, setembro: 9, outubro: 10, novembro: 11,
  dezembro: 12,
  // Dutch.
  januari: 1, februari: 2, maart: 3, mei: 5, augustus: 8, mrt: 3,
  // Polish (genitive forms used in dates, plus common abbreviations).
  stycznia: 1, lutego: 2, marca: 3, kwietnia: 4, maja: 5, czerwca: 6,
  lipca: 7, sierpnia: 8, 'września': 9, 'października': 10,
  listopada: 11, grudnia: 12,
  sty: 1, lut: 2, kwi: 4, cze: 6, sie: 8, wrz: 9, 'paź': 10, lis: 11, gru: 12,
};

// Month-name tokens that are abbreviated despite being longer than three
// characters (or whose full form is another language's abbreviation).
const EXTRA_ABBREVIATIONS = new Set([
  'sept', 'janv', 'févr', 'avr', 'juil', 'déc',
]);

const MONTH_NAMES = Object.keys(MONTHS).sort(
  (a, b) => b.length - a.length || a.localeCompare(b),
);
const MONTH_ALT = MONTH_NAMES.map(escapeRe).join('|');

const NUMERIC_SOURCE =
  `[0-9]{4}([./\\-])[0-9]{1,2}\\1[0-9]{1,2}` +
  `|[0-9]{1,2}([./\\-])[0-9]{1,2}\\2[0-9]{4}`;
const DAY_FIRST_SOURCE =
  `[0-9]{1,2}${DATE_SEP}+(${MONTH_ALT})(?:${DATE_SEP}+|,${WS}?)[0-9]{4}`;
const MONTH_FIRST_SOURCE =
  `(${MONTH_ALT})\\.?${WS}[0-9]{1,2},?${WS}[0-9]{4}`;
const DOB_RE = new RegExp(
  `(?<![${BOUNDARY}])(?:${NUMERIC_SOURCE}|${DAY_FIRST_SOURCE}|${MONTH_FIRST_SOURCE})(?![${BOUNDARY}])`,
  'i',
);

const NUMERIC_YEAR_FIRST_RE =
  new RegExp(`^([0-9]{4})([./\\-])([0-9]{1,2})\\2([0-9]{1,2})$`);
const NUMERIC_DAY_MONTH_RE =
  new RegExp(`^([0-9]{1,2})([./\\-])([0-9]{1,2})\\2([0-9]{4})$`);

// --- configuration ---------------------------------------------------------

const DEFAULT_CONFIG = Object.freeze({
  // null = resolve day/month ordering by context and ambiguity rules only;
  // true = prefer day-first (DD/MM), false = prefer month-first (MM/DD).
  dayFirst: null,
  // A date of birth cannot lie in the future; set true to allow one.
  allowFuture: false,
  // Optional age plausibility bounds in years (null = disabled). Historical
  // dates stay valid by default; pass bounds matching the use case.
  minAge: null,
  maxAge: null,
  // Optional reference "today" as { year, month, day } (deterministic tests).
  now: null,
});

const CONFIG_KEYS = new Set(Object.keys(DEFAULT_CONFIG));
let config = DEFAULT_CONFIG;

function sanitizeConfig(options) {
  const clean = {};
  if (options === undefined || options === null) return clean;
  if (typeof options !== 'object' || Array.isArray(options)) {
    throw new TypeError('DOB configuration must be an object');
  }
  for (const key of Object.keys(options)) {
    if (!CONFIG_KEYS.has(key)) {
      throw new TypeError(`unknown DOB configuration key: ${key}`);
    }
    const value = options[key];
    if (key === 'dayFirst') {
      if (value !== null && typeof value !== 'boolean' && value !== undefined) {
        throw new TypeError('DOB dayFirst must be null, true or false');
      }
    } else if (key === 'allowFuture') {
      if (typeof value !== 'boolean') {
        throw new TypeError('DOB allowFuture must be a boolean');
      }
    } else if (key === 'minAge' || key === 'maxAge') {
      if (value !== null && (typeof value !== 'number' || value < 0 || !Number.isInteger(value))) {
        throw new TypeError(`DOB ${key} must be null or a non-negative integer`);
      }
    } else if (key === 'now') {
      if (value !== null && !isCalendarDate(value)) {
        throw new TypeError('DOB now must be null or { year, month, day }');
      }
    }
    clean[key] = value;
  }
  return clean;
}

export function configureDob(options = {}) {
  config = Object.freeze({ ...DEFAULT_CONFIG, ...sanitizeConfig(options) });
  return config;
}

export function resetDobConfig() {
  config = DEFAULT_CONFIG;
  return config;
}

/**
 * Module-wide DOB configuration. This is only the shared default — intended
 * for application-wide defaults, not tenant- or request-specific
 * configuration: any `detect()` call can override it for itself via
 * `detect(text, { recognizerOptions: { dob: { ... } } })`, which never
 * mutates this state.
 */
export function dobConfig() {
  return config;
}

function resolveConfig(options) {
  if (options === undefined || options === null) return config;
  return { ...config, ...sanitizeConfig(options) };
}

// Configuration precedence for every DOB hook: per-call options (passed by the
// engine from `detect(text, { recognizerOptions: { dob: {...} } })`) override
// the module-wide configuration set through configureDob(), which overrides
// DEFAULT_CONFIG. Module state is therefore only a shared default; separate
// detect() calls can use different date-order and plausibility rules without
// affecting one another.

/**
 * Resolve the effective DOB configuration once per detection call.
 *
 * The engine invokes this before inspecting any candidate and passes the
 * returned snapshot to every DOB hook of the call, so a concurrent
 * configureDob() can never make hooks inherit different shared defaults
 * mid-call. The snapshot is complete: it always contains every
 * DEFAULT_CONFIG key, with per-call options applied over the module-wide
 * configuration.
 */
export function prepareDobCall(options) {
  return { ...resolveConfig(options) };
}

// --- calendar helpers ------------------------------------------------------

function isLeapYear(year) {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

function daysInMonth(year, month) {
  if (month === 2) return isLeapYear(year) ? 29 : 28;
  return [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1];
}

function isCalendarDate(value) {
  return (
    value !== null && typeof value === 'object' && !Array.isArray(value)
    && Number.isInteger(value.year) && value.year >= 1 && value.year <= 9999
    && Number.isInteger(value.month) && value.month >= 1 && value.month <= 12
    && Number.isInteger(value.day) && value.day >= 1
    && value.day <= daysInMonth(value.year, value.month)
  );
}

function calendarValid(year, month, day) {
  if (!Number.isInteger(year) || year < 1 || year > 9999) return false;
  if (!Number.isInteger(month) || month < 1 || month > 12) return false;
  if (!Number.isInteger(day) || day < 1) return false;
  return day <= daysInMonth(year, month);
}

function defaultNow() {
  const t = new Date();
  return { year: t.getUTCFullYear(), month: t.getUTCMonth() + 1, day: t.getUTCDate() };
}

function resolveNow(cfg) {
  return cfg.now || defaultNow();
}

function fullYearsAt(date, now) {
  let age = now.year - date.year;
  if (now.month < date.month || (now.month === date.month && now.day < date.day)) {
    age -= 1;
  }
  return age;
}

function isFuture(date, now) {
  return (
    date.year > now.year
    || (date.year === now.year
      && (date.month > now.month
        || (date.month === now.month && date.day > now.day)))
  );
}

// --- parsing ---------------------------------------------------------------

function monthFromToken(token) {
  if (!token) return null;
  return MONTHS[token.toLowerCase()] ?? null;
}

function isAbbrevToken(token) {
  return token.length <= 3 || EXTRA_ABBREVIATIONS.has(token);
}

function resolveNumeric(year, first, second, sep, yearFirst, cfg) {
  let candidates;
  if (yearFirst) {
    // ISO-style year-first reading is preferred; the swapped reading only
    // applies when the month slot is not a valid month.
    candidates = [
      { day: second, month: first, format: `YYYY${sep}MM${sep}DD` },
      { day: first, month: second, format: `YYYY${sep}DD${sep}MM` },
    ];
  } else if (cfg.dayFirst === false) {
    candidates = [
      { day: second, month: first, format: `MM${sep}DD${sep}YYYY` },
      { day: first, month: second, format: `DD${sep}MM${sep}YYYY` },
    ];
  } else {
    candidates = [
      { day: first, month: second, format: `DD${sep}MM${sep}YYYY` },
      { day: second, month: first, format: `MM${sep}DD${sep}YYYY` },
    ];
  }
  if (cfg.dayFirst === null && !yearFirst
    && first >= 1 && first <= 12 && second >= 1 && second <= 12 && first !== second) {
    return {
      year,
      first,
      second,
      day: null,
      month: null,
      ambiguous: true,
      format: `DD${sep}MM${sep}YYYY|MM${sep}DD${sep}YYYY`,
    };
  }
  for (const candidate of candidates) {
    if (calendarValid(year, candidate.month, candidate.day)) {
      return { year, first, second, ...candidate, ambiguous: false };
    }
  }
  return null;
}

/**
 * Parse a date-of-birth candidate into its components.
 *
 * Returns null for unparseable text, and an object with `year`, `day`,
 * `month`, `ambiguous`, `format` and (for numeric dates) `first`/`second`
 * otherwise. For ambiguous dates `day`/`month` stay null: the caller decides
 * whether a canonical value may be manufactured (it is not, by default).
 */
export function parseDateOfBirth(raw, options) {
  const cfg = resolveConfig(options);
  const s = collapseWhitespace(String(raw ?? ''));
  if (!s) return null;
  let m = NUMERIC_YEAR_FIRST_RE.exec(s);
  if (m) {
    const resolved = resolveNumeric(+m[1], +m[3], +m[4], m[2], true, cfg);
    return resolved ? { ...resolved, yearFirst: true } : null;
  }
  m = NUMERIC_DAY_MONTH_RE.exec(s);
  if (m) {
    const resolved = resolveNumeric(+m[4], +m[1], +m[3], m[2], false, cfg);
    return resolved ? { ...resolved, yearFirst: false } : null;
  }
  const spaced = collapseWhitespace(s.replace(/[.,\-]+/g, ' '));
  const parts = spaced.split(' ');
  if (parts.length !== 3) return null;
  if (/^[0-9]{1,2}$/.test(parts[0]) && /^[0-9]{4}$/.test(parts[2])) {
    const month = monthFromToken(parts[1]);
    if (month === null) return null;
    return {
      year: +parts[2],
      day: +parts[0],
      month,
      ambiguous: false,
      yearFirst: false,
      format: dayMonthNameFormat(s.toLowerCase(), parts[1].toLowerCase()),
    };
  }
  if (/^[0-9]{1,2}$/.test(parts[1]) && /^[0-9]{4}$/.test(parts[2])) {
    const month = monthFromToken(parts[0]);
    if (month === null) return null;
    return {
      year: +parts[2],
      day: +parts[1],
      month,
      ambiguous: false,
      yearFirst: false,
      format: monthDayNameFormat(s.toLowerCase(), parts[0].toLowerCase()),
    };
  }
  return null;
}

function dayMonthNameFormat(lowerRaw, token) {
  const abbrev = isAbbrevToken(token);
  if (lowerRaw.includes(`-${token}`) || lowerRaw.includes(`${token}-`)) {
    return abbrev ? 'DD-MMM-YYYY' : 'DD-Month-YYYY';
  }
  return abbrev ? 'DD MMM YYYY' : 'DD Month YYYY';
}

function monthDayNameFormat(lowerRaw, token) {
  const abbrev = isAbbrevToken(token);
  if (/[0-9]{1,2}\s*,/.test(lowerRaw)) return abbrev ? 'MMM DD, YYYY' : 'Month DD, YYYY';
  return abbrev ? 'MMM DD YYYY' : 'Month DD YYYY';
}

// --- validation and canonicalisation ---------------------------------------

/**
 * Calendar validity plus the configured plausibility rules. Ambiguous dates
 * are accepted when at least one reading is plausible; they still carry no
 * canonical value.
 */
export function dobDateValid(raw, options) {
  const interp = parseDateOfBirth(raw, options);
  if (!interp) return false;
  const cfg = resolveConfig(options);
  const now = resolveNow(cfg);
  const candidates = interp.ambiguous
    ? [[interp.first, interp.second], [interp.second, interp.first]]
    : [[interp.day, interp.month]];
  for (const [day, month] of candidates) {
    if (!calendarValid(interp.year, month, day)) continue;
    const date = { year: interp.year, month, day };
    if (!cfg.allowFuture && isFuture(date, now)) continue;
    if (cfg.minAge !== null || cfg.maxAge !== null) {
      const age = fullYearsAt(date, now);
      if (cfg.minAge !== null && age < cfg.minAge) continue;
      if (cfg.maxAge !== null && age > cfg.maxAge) continue;
    }
    return true;
  }
  return false;
}

/**
 * Canonical ISO-8601 form, or null for ambiguous dates: ambiguity is reported
 * explicitly instead of manufacturing a canonical date.
 */
export function canonicalDateOfBirth(raw, options) {
  const interp = parseDateOfBirth(raw, options);
  if (!interp || interp.ambiguous || interp.day === null || interp.month === null) {
    return null;
  }
  return `${String(interp.year).padStart(4, '0')}-${String(interp.month).padStart(2, '0')}-${String(interp.day).padStart(2, '0')}`;
}

export function dobExtras(raw, options) {
  const interp = parseDateOfBirth(raw, options);
  return {
    original: String(raw),
    date_format: interp ? interp.format : null,
    date_ambiguous: interp ? interp.ambiguous : false,
  };
}

// --- context ---------------------------------------------------------------

const STRONG_LABELS = [
  'dob', 'd.o.b', 'date of birth', 'birth date', 'birthdate',
  'जन्म तिथि', 'जन्म तारीख', 'जन्म दिनांक',
  'janm tithi', 'janm tarikh', 'janm dinank',
  'geburtsdatum', 'date de naissance', 'fecha de nacimiento',
  'data di nascita', 'geboortedatum', 'data de nascimento',
  'data urodzenia', 'syntymäaika', 'födelsedatum', 'fødselsdato',
];
const GENERIC_LABELS = [
  'born', 'birth', 'geboren', 'nacimiento', 'nascita', 'nascimento',
  'janm', 'जन्म',
];
const CONTEXT_KEYWORDS = [...STRONG_LABELS, ...GENERIC_LABELS];

const NEGATIVE_LABELS = [
  'invoice', 'invoice date', 'bill date', 'statement date',
  'transaction', 'transaction date', 'txn',
  'booking', 'booking date', 'reservation', 'reservation date',
  'expiry', 'expiry date', 'expires', 'expires on', 'expiration',
  'expiration date', 'valid until', 'valid thru', 'valid through',
  'valid till', 'valid upto', 'valid up to', 'valid from',
  'issue date', 'date of issue', 'issued on', 'issued',
  'appointment', 'appointment date', 'employment', 'joining',
  'joining date', 'date of joining', 'start date', 'end date',
  'order date', 'purchase date', 'purchased on', 'delivery date',
  'dispatch date', 'shipment date', 'due date', 'payment due',
];

// Context keywords are matched with the shared boundary rules; the proximity
// check below needs positions, so the label patterns are compiled locally.
// Each label carries its classification: strong/explicit, weak/generic, or
// negative (transactional). Positive labels are scanned before negative ones
// so exact-gap ties keep the positive reading (previous behaviour).
const LABEL_BOUNDARY = 'A-Za-z0-9_\\u0900-\\u0D7F';
const CONTEXT_ENTRIES = [
  ...STRONG_LABELS.map((keyword) => ({ keyword, pattern: compileLabel(keyword), strong: true })),
  ...GENERIC_LABELS.map((keyword) => ({ keyword, pattern: compileLabel(keyword), strong: false })),
];
const NEGATIVE_ENTRIES = NEGATIVE_LABELS.map(
  (keyword) => ({ keyword, pattern: compileLabel(keyword), negative: true }),
);
const ALL_ENTRIES = [...CONTEXT_ENTRIES, ...NEGATIVE_ENTRIES];

function compileLabel(word) {
  const body = word.split(' ').map(escapeRe).join(WS + '+');
  return new RegExp(
    `(?<![${LABEL_BOUNDARY}])${body}(?![${LABEL_BOUNDARY}])`,
    'gi',
  );
}

/**
 * Nearest label to a candidate span inside `window`, or null. `preceding`
 * selects labels that end before the span (gap = span start - label end);
 * otherwise labels that start after it (gap = label start - span end).
 * Labels overlapping the span are ignored. Exact ties keep the earlier entry
 * (strong before generic before negative).
 */
function nearestLabel(window, matchStart, matchEnd, preceding, entries = ALL_ENTRIES) {
  let best = null;
  for (const entry of entries) {
    entry.pattern.lastIndex = 0;
    let match;
    while ((match = entry.pattern.exec(window)) !== null) {
      const keywordStart = match.index;
      const keywordEnd = keywordStart + match[0].length;
      let gap;
      if (preceding) {
        if (keywordEnd > matchStart) {
          if (match[0].length === 0) break;
          continue;
        }
        gap = matchStart - keywordEnd;
      } else {
        if (keywordStart < matchEnd) {
          if (match[0].length === 0) break;
          continue;
        }
        gap = keywordStart - matchEnd;
      }
      if (best === null || gap < best.gap) {
        best = { gap, keyword: entry.keyword, strong: entry.strong, negative: entry.negative };
      }
      if (match[0].length === 0) break;
    }
  }
  return best;
}

/**
 * The label that immediately precedes a date is the one that names it, so the
 * match is disqualified when the nearest preceding label is transactional
 * (invoice, expiry, issue date, ...). When no label precedes the date, the
 * nearest following label decides instead. The engine's context-required gate
 * has already confirmed a DOB label exists in the window.
 *
 * The candidate position comes from the engine-supplied match context
 * (`start`/`end` in the normalised text, `windowStart` the window slice
 * origin); it is never reconstructed by searching for the matched text, so
 * repeated identical dates inside one window are each associated with their
 * own label.
 */
export function dobDisqualified(raw, window, preceding, recognizerId, match, options) {
  if (!window) return false;
  if (!hasKeywordMatch(CONTEXT_KEYWORDS, window)) return false;
  if (!match) return false;
  const start = match.start - match.windowStart;
  const end = start + (match.end - match.start);
  if (start < 0 || end > window.length) return false;
  const label = nearestLabel(window, start, end, true);
  if (label) return Boolean(label.negative);
  const following = nearestLabel(window, start, end, false);
  return following ? Boolean(following.negative) : false;
}

/**
 * Strength follows the label associated with *this* date candidate — the
 * nearest preceding label, or the nearest following one — not the strongest
 * label that happens to share the context window. Explicit labels (DOB,
 * D.O.B., Date of birth, Geburtsdatum, जन्म तिथि, ...) yield "strong";
 * generic ones (Born, जन्म, ...) yield "weak". Without match context (direct
 * legacy calls) the classification falls back to any strong label in the
 * window, matching the pre-position-aware behaviour.
 */
function dobStrength(raw, window, match) {
  const fallback = hasKeywordMatch(STRONG_LABELS, window) ? 'strong' : 'weak';
  if (!window) return 'weak';
  if (!match) return fallback;
  const start = match.start - match.windowStart;
  const end = start + (match.end - match.start);
  if (start < 0 || end > window.length) return fallback;
  let label = nearestLabel(window, start, end, true, CONTEXT_ENTRIES);
  if (!label) label = nearestLabel(window, start, end, false, CONTEXT_ENTRIES);
  if (!label) return fallback;
  return label.strong ? 'strong' : 'weak';
}

registerRecognizer({
  id: 'dob',
  entityType: 'DATE_OF_BIRTH',
  category: 'personal',
  region: 'GLOBAL',
  countries: [],
  sensitivity: 'high',
  description:
    'Date of birth (context required; calendar-validated; ambiguous day/month ordering preserved)',
  regex: DOB_RE,
  placeholder: '<DATE_OF_BIRTH>',
  priority: 40,
  contextRequired: true,
  contextKeywords: CONTEXT_KEYWORDS,
  validator: dobDateValid,
  canonicalizer: canonicalDateOfBirth,
  resultExtras: dobExtras,
  reportsValidated: true,
  disqualifiedIf: dobDisqualified,
  strengthFn: dobStrength,
  prepareCall: prepareDobCall,
  aliases: ['date_of_birth'],
});

function escapeRe(part) {
  return String(part).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}
