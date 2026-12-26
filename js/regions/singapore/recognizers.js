// Singapore identifier recognizers.

import { hasKeywordMatch } from '../../core/context.js';
import { candidateSpans } from '../../core/digit-runs.js';
import { asciiDigits } from '../../core/normalization.js';
import { registerRecognizer } from '../../registry/registry.js';

const NRIC_FIN_RE = /(?<![A-Za-z0-9])[STFGMstfgm][0-9]{7}[A-Za-z](?![A-Za-z0-9])/g;
const UEN_RE = /(?<![A-Za-z0-9])(?:[0-9]{8}[A-Za-z]|[0-9]{9}[A-Za-z]|[RSTrst][0-9]{2}[A-Za-z]{2}[0-9]{4}[A-Za-z])(?![A-Za-z0-9])/g;
// The regex consumes the whole digit run after the (+65) prefix so a
// trailing glued number (a reference, another phone) cannot hide the
// number; `narrow` re-finds the 8-digit phone inside the run.
const SG_PHONE_RE = /(?<![A-Za-z0-9])(?:\+65[ -]?)?(?:6[0-9]{3}|[89][0-9]{3})[ -]?[0-9]{4}(?:(?:-| )?[0-9])*(?![ -]?[0-9])(?![A-Za-z0-9])/g;

function narrowSgPhone(raw, match) {
  const prefix = raw.match(/^\+65[ -]?/);
  const prefixEnd = prefix ? prefix[0].length : 0;
  for (const [from, to] of candidateSpans(raw, prefixEnd, 8, 8)) {
    const text = match.text.slice(match.start, match.start + to);
    if (sgPhoneValid(text)) {
      return { start: match.start, end: match.start + to };
    }
  }
  return null;
}

const NRIC_WEIGHTS = [2, 7, 6, 5, 4, 3, 2];
const NRIC_TABLES = {
  S: ['JZIHGFEDCBA', 0],
  T: ['JZIHGFEDCBA', 4],
  F: ['XWUTRQPNMLK', 0],
  G: ['XWUTRQPNMLK', 4],
  M: ['KLJNPQRTUWX', 3],
};
const UEN_BUSINESS_WEIGHTS = [10, 4, 9, 3, 8, 2, 7, 1];
const UEN_LOCAL_WEIGHTS = [10, 8, 6, 4, 9, 7, 5, 3, 1];
const UEN_OTHER_WEIGHTS = [4, 3, 5, 3, 10, 2, 2, 5, 7];
const UEN_OTHER_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWX0123456789';
const UEN_OTHER_ENTITY_TYPES = new Set([
  'CC', 'CD', 'CH', 'CL', 'CM', 'CP', 'CS', 'CX', 'DP', 'FB', 'FC',
  'FM', 'FN', 'GA', 'GB', 'GS', 'HS', 'LL', 'LP', 'MB', 'MC', 'MD',
  'MH', 'MM', 'MQ', 'NB', 'NR', 'PA', 'PB', 'PF', 'RF', 'RP', 'SM',
  'SS', 'TC', 'TU', 'VH', 'XL', 'VC',
]);

export function nricChecksumLetter(prefix, digits) {
  const key = String(prefix).toUpperCase();
  if (!NRIC_TABLES[key]) throw new RangeError('unknown NRIC/FIN prefix');
  const value = String(digits);
  if (value.length !== 7 || !/^[0-9]{7}$/.test(value)) throw new RangeError('NRIC/FIN needs seven digits');
  let total = 0;
  for (let i = 0; i < 7; i += 1) total += Number(value[i]) * NRIC_WEIGHTS[i];
  const [table, offset] = NRIC_TABLES[key];
  let remainder = (total + offset) % 11;
  if (key === 'M') remainder = 10 - remainder;
  return table[remainder];
}

export function nricValid(value) {
  const s = String(value).trim().toUpperCase();
  if (!/^[STFGM][0-9]{7}[A-Z]$/.test(s)) return false;
  try {
    return nricChecksumLetter(s[0], s.slice(1, 8)) === s[8];
  } catch {
    return false;
  }
}

export function uenChecksumLetter(body) {
  const s = String(body).trim().toUpperCase();
  if (s.length === 8 && /^[0-9]{8}$/.test(s)) {
    let total = 0;
    for (let i = 0; i < 8; i += 1) total += Number(s[i]) * UEN_BUSINESS_WEIGHTS[i];
    return 'XMKECAWLJDB'[total % 11];
  }
  if (s.length === 9 && /^[0-9]{9}$/.test(s)) {
    let total = 0;
    for (let i = 0; i < 9; i += 1) total += Number(s[i]) * UEN_LOCAL_WEIGHTS[i];
    return 'ZKCMDNERGWH'[total % 11];
  }
  if (s.length === 9 && 'RST'.includes(s[0])) {
    let total = 0;
    for (let i = 0; i < 9; i += 1) {
      const index = UEN_OTHER_ALPHABET.indexOf(s[i]);
      if (index < 0) throw new RangeError('unsupported character in UEN');
      total += index * UEN_OTHER_WEIGHTS[i];
    }
    return UEN_OTHER_ALPHABET[((total - 5) % 11 + 11) % 11];
  }
  throw new RangeError('unsupported UEN body');
}

export function uenValid(value) {
  const s = String(value).replace(/\s+/g, '').toUpperCase();
  const currentYear = new Date().getFullYear();
  if (s.length === 9 && /^[0-9]{8}[A-Z]$/.test(s)) {
    return uenChecksumLetter(s.slice(0, 8)) === s[8];
  }
  if (s.length === 10) {
    if (/^[0-9]{9}[A-Z]$/.test(s)) {
      const year = Number(s.slice(0, 4));
      if (!(year >= 1800 && year <= currentYear + 1)) return false;
      return uenChecksumLetter(s.slice(0, 9)) === s[9];
    }
    if (/^[RST][0-9]{2}[A-Z]{2}[0-9]{4}[A-Z]$/.test(s)) {
      if (!UEN_OTHER_ENTITY_TYPES.has(s.slice(3, 5))) return false;
      if (s[0] === 'T' && Number(s.slice(1, 3)) > currentYear % 100) return false;
      return uenChecksumLetter(s.slice(0, 9)) === s[9];
    }
    return false;
  }
  return false;
}

function sgPhoneDigits(raw) {
  const digits = asciiDigits(raw);
  if (digits.startsWith('65') && digits.length === 10) return digits.slice(2);
  return digits;
}

export function sgPhoneValid(value) {
  let digits = asciiDigits(value);
  if (digits.startsWith('65') && digits.length === 10) digits = digits.slice(2);
  return digits.length === 8 && '689'.includes(digits[0]);
}

const SG_PHONE_KEYWORDS = ['phone', 'call', 'mobile', 'cell', 'tel', 'telephone', 'contact', 'whatsapp', 'text', 'fax', 'hp', 'handphone'];
const NEGATIVE = ['order', 'tracking', 'reference', 'timestamp', 'sku', 'batch', 'ticket', 'log'];

function sgPhoneAllowed(raw, window) {
  if (String(raw).trim().startsWith('+')) return false;
  return !hasKeywordMatch(SG_PHONE_KEYWORDS, window);
}

function sgPhoneStrength(raw, window) {
  if (String(raw).trim().startsWith('+65')) return 'strong';
  return hasKeywordMatch(SG_PHONE_KEYWORDS, window) ? 'strong' : 'weak';
}

registerRecognizer({
  id: 'nric',
  entityType: 'SG_NRIC',
  category: 'identity',
  region: 'SG',
  countries: ['SG'],
  sensitivity: 'high',
  description: 'Singapore NRIC (S/T series, checksum validated)',
  regex: NRIC_FIN_RE,
  placeholder: '<SG_NRIC>',
  priority: 410,
  checksumValidated: true,
  validator: (raw) => nricValid(raw) && 'ST'.includes(String(raw)[0].toUpperCase()),
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});

registerRecognizer({
  id: 'fin',
  entityType: 'SG_FIN',
  category: 'identity',
  region: 'SG',
  countries: ['SG'],
  sensitivity: 'high',
  description: 'Singapore FIN (F/G/M series, checksum validated)',
  regex: NRIC_FIN_RE,
  placeholder: '<SG_FIN>',
  priority: 412,
  checksumValidated: true,
  validator: (raw) => nricValid(raw) && 'FGM'.includes(String(raw)[0].toUpperCase()),
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});

registerRecognizer({
  id: 'uen',
  entityType: 'SG_UEN',
  category: 'tax_business',
  region: 'SG',
  countries: ['SG'],
  sensitivity: 'medium',
  description: 'Singapore Unique Entity Number (business/entity identifier, checksum validated)',
  regex: UEN_RE,
  placeholder: '<SG_UEN>',
  priority: 414,
  checksumValidated: true,
  isBusinessIdentifier: true,
  validator: uenValid,
  canonicalizer: (raw) => String(raw).replace(/\s+/g, '').toUpperCase(),
});

registerRecognizer({
  id: 'sg_phone',
  entityType: 'SG_PHONE',
  category: 'contact',
  region: 'SG',
  countries: ['SG'],
  sensitivity: 'medium',
  description: 'Singapore phone number (+65 or bare 6/8/9 prefix, context required for bare)',
  regex: SG_PHONE_RE,
  placeholder: '<SG_PHONE>',
  priority: 95,
  contextKeywords: SG_PHONE_KEYWORDS,
  negativeContext: NEGATIVE,
  negativeExempt: (raw) => String(raw).trim().startsWith('+65'),
  disqualifiedIf: sgPhoneAllowed,
  validator: sgPhoneValid,
  canonicalizer: sgPhoneDigits,
  strengthFn: sgPhoneStrength,
  narrow: narrowSgPhone,
});

export function sgPassportValid(value) {
  return /^[EK][0-9]{7}[A-Z]$/.test(String(value).trim().toUpperCase());
}

export function sgBankAccountValid(value) {
  return /^[0-9]{9,12}$/.test(String(value).trim());
}

registerRecognizer({
  id: 'sg_passport',
  entityType: 'SG_PASSPORT',
  category: 'identity',
  region: 'SG',
  countries: ['SG'],
  sensitivity: 'high',
  description: 'Singapore passport number (E/K prefix; format only, context required)',
  regex: /(?<![A-Za-z0-9])[EKek][0-9]{7}[A-Za-z](?![A-Za-z0-9])/g,
  placeholder: '<SG_PASSPORT>',
  priority: 440,
  contextRequired: true,
  contextKeywords: ['passport', 'passport number', 'passport no', 'passport no.', 'travel document', 'sg passport', 'singapore passport'],
  validator: sgPassportValid,
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});

registerRecognizer({
  id: 'sg_bank_account',
  entityType: 'SG_BANK_ACCOUNT',
  category: 'financial',
  region: 'SG',
  countries: ['SG'],
  sensitivity: 'high',
  description: 'Singapore bank account number (9-12 digits, no national checksum; context required)',
  regex: /(?<![A-Za-z0-9])(?<![0-9][ -])[0-9]{9,12}(?![A-Za-z0-9])(?![ -]?[0-9])/g,
  placeholder: '<SG_BANK_ACCOUNT>',
  priority: 920,
  contextRequired: true,
  contextKeywords: ['bank account', 'account number', 'account no', 'account #', 'bank', 'deposit', 'savings', 'current account', 'paynow', 'fast', 'giro', 'beneficiary', 'transfer'],
  negativeContext: NEGATIVE,
  validator: sgBankAccountValid,
  canonicalizer: asciiDigits,
});
