import { registerRecognizer } from '../registry/registry.js';

// Country-specific IBAN lengths (ISO 13616 registry).
export const IBAN_LENGTHS = Object.freeze({
  AD: 24, AE: 23, AL: 28, AT: 20, AZ: 28,
  BA: 20, BE: 16, BG: 22, BH: 22, BR: 29, BY: 28,
  CH: 21, CR: 22, CY: 28, CZ: 24, DE: 22, DJ: 27,
  DK: 18, DO: 28, EE: 20, EG: 29, ES: 24, FI: 18,
  FK: 18, FO: 18, FR: 27, GB: 22, GE: 22, GI: 23,
  GL: 18, GR: 27, GT: 28, HR: 21, HU: 28, IE: 22,
  IL: 23, IQ: 23, IS: 26, IT: 27, JO: 30, KW: 30,
  KZ: 20, LB: 28, LC: 32, LI: 21, LT: 20, LU: 20,
  LV: 21, LY: 25, MC: 27, MD: 24, ME: 22, MK: 19,
  MR: 27, MT: 31, MU: 30, NI: 28, NL: 18, NO: 15,
  OM: 23, PK: 24, PL: 28, PS: 29, PT: 25, QA: 29,
  RO: 24, RS: 22, SA: 24, SC: 31, SD: 18, SE: 24,
  SI: 19, SK: 24, SM: 27, SO: 23, ST: 25, SV: 28,
  TL: 23, TN: 24, TR: 26, UA: 29, VA: 22, VG: 24,
  XK: 20, YE: 30,
});
export const IBAN_COUNTRIES = Object.freeze(Object.keys(IBAN_LENGTHS).sort());

// One alternative per country: the country code pins the exact length, so
// a following word (`BE68539007547034 from John`) can never be absorbed
// into a longer, invalid candidate — previously the pattern tried the
// longest country length first and validation never retried shorter ones.
function countryPattern(code, length) {
  let body = `${code}[0-9]{2}`;
  const remaining = length - 4;
  const full = Math.floor(remaining / 4);
  const rem = remaining % 4;
  if (full) body += `(?:[ -]?[A-Z0-9]{4}){${full}}`;
  if (rem) body += `(?:[ -]?[A-Z0-9]{${rem}})`;
  return body;
}

const IBAN_BODY = IBAN_COUNTRIES.map(
  (code) => countryPattern(code, IBAN_LENGTHS[code]),
).join('|');
// Case-insensitive so lowercase IBANs keep matching, as before.
const IBAN_RE = new RegExp(
  `(?<![A-Za-z0-9])(?:${IBAN_BODY})(?![A-Za-z0-9])`,
  'gi',
);

export function compactIban(value) {
  return String(value).replace(/[\s-]/g, '').toUpperCase();
}

export function ibanValid(value) {
  const compact = compactIban(value);
  if (compact.length < 15) return false;
  const country = compact.slice(0, 2);
  const expected = IBAN_LENGTHS[country];
  if (expected === undefined || compact.length !== expected) return false;
  if (!/^[A-Z]{2}[0-9]{2}[A-Z0-9]+$/.test(compact)) return false;
  const rearranged = compact.slice(4) + compact.slice(0, 4);
  let mod = 0;
  for (const ch of rearranged) {
    if (ch >= '0' && ch <= '9') {
      mod = (mod * 10 + Number(ch)) % 97;
    } else {
      const n = ch.charCodeAt(0) - 55; // A=10 .. Z=35
      mod = (mod * 100 + n) % 97;
    }
  }
  return mod === 1;
}

registerRecognizer({
  id: 'iban',
  entityType: 'IBAN_CODE',
  category: 'financial',
  region: 'GLOBAL',
  countries: IBAN_COUNTRIES,
  sensitivity: 'high',
  description: 'International Bank Account Number (mod-97 and country length checked)',
  regex: IBAN_RE,
  placeholder: '<IBAN>',
  priority: 30,
  checksumValidated: true,
  validator: ibanValid,
  canonicalizer: compactIban,
});
