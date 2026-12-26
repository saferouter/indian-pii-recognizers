// United States identifier recognizers.

import { hasKeywordMatch } from '../../core/context.js';
import { asciiDigits } from '../../core/normalization.js';
import { registerRecognizer } from '../../registry/registry.js';

const SSN_RE = /(?<![A-Za-z0-9])(?:[0-9]{3}-[0-9]{2}-[0-9]{4}|[0-9]{3} [0-9]{2} [0-9]{4}|[0-9]{9})(?![A-Za-z0-9])/g;
const ITIN_RE = /(?<![A-Za-z0-9])(?:[0-9]{3}-[0-9]{2}-[0-9]{4}|[0-9]{3} [0-9]{2} [0-9]{4}|[0-9]{9})(?![A-Za-z0-9])/g;
const EIN_RE = /(?<![A-Za-z0-9])[0-9]{2}-[0-9]{7}(?![A-Za-z0-9])/g;

const ITIN_GROUPS = new Set([
  ...Array.from({ length: 19 }, (_, i) => 70 + i),
  90, 91, 92,
  ...Array.from({ length: 6 }, (_, i) => 94 + i),
]);

const EIN_PREFIXES = new Set();
for (const range of [
  [1, 6], [10, 16], [20, 27], [30, 39], [40, 48],
  [50, 68], [71, 77], [80, 88], [90, 95],
]) {
  for (let n = range[0]; n <= range[1]; n += 1) {
    EIN_PREFIXES.add(String(n).padStart(2, '0'));
  }
}
EIN_PREFIXES.add('98');
EIN_PREFIXES.add('99');

export function ssnValid(value) {
  const digits = asciiDigits(value);
  if (digits.length !== 9) return false;
  const area = Number(digits.slice(0, 3));
  const group = Number(digits.slice(3, 5));
  const serial = Number(digits.slice(5, 9));
  if (area === 0 || area === 666 || area >= 900) return false;
  if (group === 0 || serial === 0) return false;
  return true;
}

export function itinValid(value) {
  const digits = asciiDigits(value);
  if (digits.length !== 9 || digits[0] !== '9') return false;
  return ITIN_GROUPS.has(Number(digits.slice(3, 5)));
}

export function einValid(value) {
  const raw = String(value).trim();
  if (!/^[0-9]{2}-[0-9]{7}$/.test(raw)) return false;
  return EIN_PREFIXES.has(raw.slice(0, 2));
}

export function routingValid(value) {
  const s = String(value).trim();
  if (!/^[0-9]{9}$/.test(s)) return false;
  const prefix = Number(s.slice(0, 2));
  const ranges = [[0, 12], [21, 32], [61, 72], [80, 80]];
  if (!ranges.some(([lo, hi]) => prefix >= lo && prefix <= hi)) return false;
  let total = 0;
  const weights = [3, 7, 1];
  for (let i = 0; i < s.length; i += 1) total += Number(s[i]) * weights[i % 3];
  return total % 10 === 0;
}

const US_PHONE_RE = /(?<![A-Za-z0-9])(?:\+1[ .-]?)?(?:\([2-9][0-9]{2}\)|[2-9][0-9]{2})[ .-]?[2-9][0-9]{2}[ .-]?[0-9]{4}(?![A-Za-z0-9])/g;

export function usPassportValid(value) {
  return /^(?:[0-9]{9}|C[0-9]{8})$/.test(String(value).trim().toUpperCase());
}

export function usDlValid(value) {
  const s = String(value).trim().toUpperCase();
  return /^[A-Z][0-9]{7}$/.test(s)
    || /^[A-Z][0-9]{12}$/.test(s)
    || /^[A-Z][0-9]{11}$/.test(s)
    || /^[0-9]{9}$/.test(s)
    || /^[0-9]{8}$/.test(s);
}

export function usBankAccountValid(value) {
  return /^[0-9]{8,17}$/.test(String(value).trim());
}

function usPhoneDigits(raw) {
  const digits = asciiDigits(raw);
  if (digits.length === 11 && digits[0] === '1') return digits.slice(1);
  return digits;
}

export function usPhoneValid(value) {
  let digits = asciiDigits(value);
  if (digits.length === 11 && digits[0] === '1') digits = digits.slice(1);
  if (digits.length !== 10) return false;
  const area = digits.slice(0, 3);
  const exchange = digits.slice(3, 6);
  if ('01'.includes(area[0]) || '01'.includes(exchange[0])) return false;
  if (area.slice(1) === '11' || exchange.slice(1) === '11') return false;
  return true;
}

const PHONE_KEYWORDS = ['phone', 'call', 'mobile', 'cell', 'tel', 'telephone', 'contact', 'whatsapp', 'text', 'fax'];
const NEGATIVE = ['order', 'tracking', 'reference', 'timestamp', 'sku', 'batch', 'ticket'];

function usPhoneStrength(raw, window) {
  if (raw.startsWith('+1') || hasKeywordMatch(PHONE_KEYWORDS, window)) return 'strong';
  return 'weak';
}

registerRecognizer({
  id: 'ssn',
  entityType: 'US_SSN',
  category: 'identity',
  region: 'US',
  countries: ['US'],
  sensitivity: 'high',
  description: 'United States Social Security Number (structural SSA rules, no checksum)',
  regex: SSN_RE,
  placeholder: '<US_SSN>',
  priority: 330,
  contextRequired: true,
  contextKeywords: ['ssn', 'social security', 'social security number', 'social security no', 'ssn number'],
  validator: ssnValid,
  canonicalizer: asciiDigits,
});

registerRecognizer({
  id: 'itin',
  entityType: 'US_ITIN',
  category: 'tax_business',
  region: 'US',
  countries: ['US'],
  sensitivity: 'high',
  description: 'United States Individual Taxpayer Identification Number',
  regex: ITIN_RE,
  placeholder: '<US_ITIN>',
  priority: 340,
  contextRequired: true,
  contextKeywords: ['itin', 'individual taxpayer identification', 'individual taxpayer identification number', 'taxpayer identification number'],
  validator: itinValid,
  canonicalizer: asciiDigits,
});

registerRecognizer({
  id: 'ein',
  entityType: 'US_EIN',
  category: 'tax_business',
  region: 'US',
  countries: ['US'],
  sensitivity: 'medium',
  description: 'United States Employer Identification Number (business identifier)',
  regex: EIN_RE,
  placeholder: '<US_EIN>',
  priority: 350,
  isBusinessIdentifier: true,
  contextRequired: true,
  contextKeywords: ['ein', 'employer identification', 'employer identification number', 'fein', 'federal tax id', 'federal tax identification'],
  validator: einValid,
  canonicalizer: asciiDigits,
});

registerRecognizer({
  id: 'us_passport',
  entityType: 'US_PASSPORT',
  category: 'identity',
  region: 'US',
  countries: ['US'],
  sensitivity: 'high',
  description: 'United States passport number (9 digits, context required)',
  regex: /(?<![A-Za-z0-9])(?:[0-9]{9}|C[0-9]{8})(?![A-Za-z0-9])/g,
  placeholder: '<US_PASSPORT>',
  priority: 360,
  contextRequired: true,
  contextKeywords: ['passport', 'passport number', 'passport no', 'passport no.', 'travel document', 'us passport', 'united states passport'],
  validator: usPassportValid,
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});

registerRecognizer({
  id: 'us_drivers_license',
  entityType: 'US_DRIVERS_LICENSE',
  category: 'identity',
  region: 'US',
  countries: ['US'],
  sensitivity: 'high',
  description: "United States driver's licence (heuristic shapes for CA, FL, IL, NY, TX, PA; context required)",
  regex: /(?<![A-Za-z0-9])(?:[A-Za-z][0-9]{11,12}|[A-Za-z][0-9]{7}|[0-9]{8,9})(?![A-Za-z0-9])/g,
  placeholder: '<US_DRIVERS_LICENSE>',
  priority: 370,
  contextRequired: true,
  contextKeywords: ['driver license', "driver's license", 'drivers license', 'driving license', 'driver licence', 'drivers licence', 'driving licence', 'dl', 'dl no'],
  validator: usDlValid,
  canonicalizer: (raw) => String(raw).replace(/[^A-Za-z0-9]/g, '').toUpperCase(),
});

registerRecognizer({
  id: 'us_routing_number',
  entityType: 'US_ROUTING_NUMBER',
  category: 'financial',
  region: 'US',
  countries: ['US'],
  sensitivity: 'medium',
  description: 'United States ABA routing transit number (checksum and prefix checked)',
  regex: /(?<![A-Za-z0-9])[0-9]{9}(?![A-Za-z0-9])/g,
  placeholder: '<US_ROUTING_NUMBER>',
  priority: 380,
  checksumValidated: true,
  validator: routingValid,
  canonicalizer: asciiDigits,
});

registerRecognizer({
  id: 'us_bank_account',
  entityType: 'US_BANK_ACCOUNT',
  category: 'financial',
  region: 'US',
  countries: ['US'],
  sensitivity: 'high',
  description: 'United States bank account number (8-17 digits, context required)',
  regex: /(?<![A-Za-z0-9])(?<![0-9][ -])[0-9]{8,17}(?![A-Za-z0-9])(?![ -]?[0-9])/g,
  placeholder: '<US_BANK_ACCOUNT>',
  priority: 910,
  contextRequired: true,
  contextKeywords: ['bank account', 'account number', 'account no', 'account #', 'checking', 'savings', 'ach', 'wire', 'deposit', 'beneficiary'],
  negativeContext: NEGATIVE,
  validator: usBankAccountValid,
  canonicalizer: asciiDigits,
});

registerRecognizer({
  id: 'us_phone',
  entityType: 'US_PHONE',
  category: 'contact',
  region: 'US',
  countries: ['US'],
  sensitivity: 'medium',
  description: 'United States NANP phone number (area/exchange rules, +1 or context)',
  regex: US_PHONE_RE,
  placeholder: '<US_PHONE>',
  priority: 400,
  contextKeywords: PHONE_KEYWORDS,
  negativeContext: NEGATIVE,
  negativeExempt: (raw) => String(raw).startsWith('+1'),
  validator: usPhoneValid,
  canonicalizer: usPhoneDigits,
  strengthFn: usPhoneStrength,
});
