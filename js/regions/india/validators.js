// Check-digit and structural validators for Indian identifiers.

import { asciiDigits, collapseWhitespace, normalizeDigits } from '../../core/normalization.js';

const VERHOEFF_D = [
  [0,1,2,3,4,5,6,7,8,9], [1,2,3,4,0,6,7,8,9,5], [2,3,4,0,1,7,8,9,5,6],
  [3,4,0,1,2,8,9,5,6,7], [4,0,1,2,3,9,5,6,7,8], [5,9,8,7,6,0,4,3,2,1],
  [6,5,9,8,7,1,0,4,3,2], [7,6,5,9,8,2,1,0,4,3], [8,7,6,5,9,3,2,1,0,4],
  [9,8,7,6,5,4,3,2,1,0],
];
const VERHOEFF_P = [
  [0,1,2,3,4,5,6,7,8,9], [1,5,7,6,2,8,3,0,9,4], [5,8,0,3,7,9,6,1,4,2],
  [8,9,1,6,0,4,3,5,2,7], [9,4,5,3,1,2,6,8,7,0], [4,2,8,6,5,7,3,9,0,1],
  [2,7,9,3,8,0,6,4,1,5], [7,0,4,6,9,1,3,2,5,8],
];
const VERHOEFF_INV = [0,4,3,2,1,5,6,7,8,9];

export function verhoeffValid(value) {
  const clean = asciiDigits(value);
  if (!clean) return false;
  let c = 0;
  const rev = clean.split('').reverse();
  for (let i = 0; i < rev.length; i += 1) c = VERHOEFF_D[c][VERHOEFF_P[i % 8][Number(rev[i])]];
  return c === 0;
}

export function verhoeffCheckDigit(prefix) {
  const clean = asciiDigits(prefix);
  if (!clean) throw new Error('prefix has no digits');
  let c = 0;
  const rev = clean.split('').reverse();
  for (let i = 0; i < rev.length; i += 1) c = VERHOEFF_D[c][VERHOEFF_P[(i + 1) % 8][Number(rev[i])]];
  return VERHOEFF_INV[c];
}

export function luhnValidDigits(value) {
  const clean = asciiDigits(value);
  if (!clean) return false;
  let total = 0;
  for (let i = 0; i < clean.length; i += 1) {
    let d = Number(clean[clean.length - 1 - i]);
    if (i % 2 === 1) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    total += d;
  }
  return total % 10 === 0;
}

export function luhnCheckDigit(prefix) {
  const clean = asciiDigits(prefix);
  if (!clean) throw new Error('prefix has no digits');
  let total = 0;
  for (let i = 0; i < clean.length; i += 1) {
    let d = Number(clean[clean.length - 1 - i]);
    if (i % 2 === 0) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    total += d;
  }
  return (10 - (total % 10)) % 10;
}

const GST_ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';

export function gstinCheckChar(first14) {
  const s = String(first14).toUpperCase();
  if (s.length !== 14 || /[^0-9A-Z]/.test(s)) {
    throw new Error('need 14 characters from 0-9A-Z');
  }
  let total = 0;
  for (let i = 0; i < 14; i += 1) {
    const product = GST_ALPHABET.indexOf(s[i]) * (i % 2 === 0 ? 1 : 2);
    total += Math.floor(product / 36) + (product % 36);
  }
  return GST_ALPHABET[(36 - (total % 36)) % 36];
}

export function gstinValid(value) {
  const s = String(value).toUpperCase();
  if (!/^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z][A-Z0-9][A-Z0-9]$/.test(s)) return false;
  return gstinCheckChar(s.slice(0, 14)) === s[14];
}

const STATE_CODES = 'AN AP AR AS BR CH CG DD DL DN GA GJ HR HP JK JH KA KL LA LD MH ML MN MP MZ NL OD OR PB PY RJ SK TN TR TS TG UK UP UT WB'.split(' ');
const STATE_SET = new Set(STATE_CODES);
const currentYear = () => new Date().getFullYear();

export const panValid = (v) => /^[A-Z]{5}[0-9]{4}[A-Z]$/.test(String(v).toUpperCase());
export const ifscValid = (v) => /^[A-Z]{4}0[A-Z0-9]{6}$/.test(String(v).toUpperCase());
export const passportValid = (v) => /^[A-Z][0-9]{7}$/.test(String(v).toUpperCase());
export const voterIdValid = (v) => /^[A-Z]{3}[0-9]{7}$/.test(String(v).toUpperCase());
export const drivingLicenceValid = (v) => {
  const s = String(v).replace(/[^A-Za-z0-9]/g, '').toUpperCase();
  if (!/^[A-Z]{2}[0-9]{2}[0-9]{4}[0-9]{7}$/.test(s)) return false;
  const year = parseInt(s.slice(4, 8), 10);
  return STATE_SET.has(s.slice(0, 2)) && year >= 1950 && year <= currentYear() + 1;
};
export const cinValid = (v) => {
  const s = String(v).trim().toUpperCase();
  if (!/^[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}$/.test(s)) return false;
  const year = parseInt(s.slice(8, 12), 10);
  return STATE_SET.has(s.slice(6, 8)) && year >= 1850 && year <= currentYear() + 1;
};
export const llpinValid = (v) => /^[A-Z]{3}-[0-9]{4}$/.test(String(v).trim().toUpperCase());
export const tanValid = (v) => /^[A-Z]{4}[0-9]{5}[A-Z]$/.test(String(v).toUpperCase());
export const dinValid = (v) => /^[0-9]{8}$/.test(String(v).trim());
export const iecValid = (v) => /^(?:[0-9]{10}|[A-Z]{5}[0-9]{4}[A-Z])$/.test(String(v).trim().toUpperCase());
export const utrValid = (v) => {
  const s = String(v).trim().toUpperCase();
  return /^[A-Z0-9]{12,22}$/.test(s) && /[0-9]/.test(s);
};

const landlineDigits = (value) => {
  let digits = asciiDigits(value);
  if (digits.startsWith('91') && (digits.length === 12 || digits.length === 13)) digits = digits.slice(2);
  if (digits.startsWith('0')) digits = digits.slice(1);
  return digits;
};
const landlineHasPrefix = (value) => {
  const digits = asciiDigits(value);
  if (digits.startsWith('0')) return true;
  return digits.startsWith('91') && (digits.length === 12 || digits.length === 13);
};
export const landlineValid = (v) => {
  const national = landlineDigits(v);
  if (!/^[0-9]{10}$/.test(national)) return false;
  if (national.startsWith('9') && !landlineHasPrefix(v)) return false;
  return true;
};
export const pincodeValid = (v) => /^[1-8][0-9]{5}$/.test(String(v).trim());
export const abhaValid = (v) => /^(?:[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{2}|[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4})$/.test(String(v).trim());
export const abhaAddressValid = (v) => /^[a-z0-9._-]{2,64}@(?:abdm|sbx|ndhm)$/.test(String(v).trim().toLowerCase());

const MONTHS = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
export const dobValid = (v) => {
  const s = collapseWhitespace(v);
  if (!s) return false;
  let day = null; let month = null; let year = null; let m = null;
  m = s.match(/^([0-9]{1,2})[/.-]([0-9]{1,2})[/.-]([0-9]{4})$/);
  if (m) { day = +m[1]; month = +m[2]; year = +m[3]; }
  if (!m) {
    m = s.match(/^([0-9]{4})[/.-]([0-9]{1,2})[/.-]([0-9]{1,2})$/);
    if (m) { year = +m[1]; month = +m[2]; day = +m[3]; }
  }
  if (!m) {
    m = s.match(/^([0-9]{1,2})[ \t]+([A-Za-z]{3,9}),?[ \t]+([0-9]{4})$/);
    if (m) { day = +m[1]; month = MONTHS[m[2].toLowerCase().slice(0, 3)] || null; year = +m[3]; }
  }
  if (!m) {
    m = s.match(/^([A-Za-z]{3,9})[ \t]+([0-9]{1,2}),?[ \t]+([0-9]{4})$/);
    if (m) { month = MONTHS[m[1].toLowerCase().slice(0, 3)] || null; day = +m[2]; year = +m[3]; }
  }
  if (!m || month === null || day === null || year === null) return false;
  if (year < 1900 || year > currentYear()) return false;
  const dt = new Date(Date.UTC(year, month - 1, day));
  return dt.getUTCFullYear() === year && dt.getUTCMonth() === month - 1 && dt.getUTCDate() === day;
};

const ADDRESS_CUE = /\b(?:road|rd|street|st|lane|nagar|colony|sector|phase|block|village|tehsil|district|taluk|apartments?|flats?|building|marg|chowk|park|society|layout|extension|cross|residency|heights|enclave|vihar)\b/i;
const INDIC_WORD_CLASS =
  '\\u0900-\\u0963\\u0970-\\u097f\\u0980-\\u09e3\\u09f0-\\u09ff' +
  '\\u0a01-\\u0a65\\u0a70-\\u0a7f\\u0a81-\\u0ae5\\u0af0-\\u0aff' +
  '\\u0b01-\\u0b65\\u0b70-\\u0b7f\\u0b82-\\u0be5\\u0bf0-\\u0bff' +
  '\\u0c00-\\u0c65\\u0c70-\\u0c7f\\u0c80-\\u0ce5\\u0cf0-\\u0cff' +
  '\\u0d00-\\u0d65\\u0d70-\\u0d7f';
const LATIN_NAME_VALID_TOKEN =
  "(?:(?:Dr|Mr|Mrs|Ms|Miss|Prof|Shri|Smt|Sri|Kumari)\\.|[A-Za-z]\\.|[A-Za-z][A-Za-z'-]*)";
const NAME_VALID_TOKEN = '(?:' + LATIN_NAME_VALID_TOKEN + '|[' + INDIC_WORD_CLASS + ']+)';
const NAME_VALID_RE = new RegExp(
  '^' + NAME_VALID_TOKEN + '(?:[ \\t]+' + NAME_VALID_TOKEN + '){1,3}$',
);
export const nameValid = (v) => {
  const s = collapseWhitespace(v);
  return s.length > 0 && s.length <= 80 && NAME_VALID_RE.test(s);
};
export const addressValid = (v) => {
  const s = collapseWhitespace(v);
  if (!s || /[.,;:!?]$/.test(s)) return false;
  return s.length >= 5 && s.length <= 240 && ADDRESS_CUE.test(s);
};

export const canonicalize = (classId, raw) => {
  const s = String(raw);
  if (['pan', 'gstin', 'ifsc', 'passport', 'voter_id', 'cin', 'llpin', 'tan', 'iec', 'utr'].includes(classId)) {
    return s.toUpperCase();
  }
  if (classId === 'driving_licence') return s.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
  if (['email', 'upi', 'abha_address'].includes(classId)) return s.toLowerCase();
  if (['aadhaar', 'mobile', 'abha', 'bank', 'creditcard', 'credit_card', 'pincode', 'din'].includes(classId)) {
    return asciiDigits(s);
  }
  if (classId === 'mobile91') return asciiDigits(s.replace(/^\+91/, ''));
  if (classId === 'landline') return landlineDigits(s);
  if (classId === 'dob') return collapseWhitespace(s);
  if (['name', 'address'].includes(classId)) return collapseWhitespace(s).toLowerCase();
  return s;
};

export const VALIDATORS = Object.freeze({
  aadhaar: verhoeffValid,
  gstin: gstinValid,
  ifsc: ifscValid,
  pan: panValid,
  abha: abhaValid,
  abha_address: abhaAddressValid,
  passport: passportValid,
  voter_id: voterIdValid,
  driving_licence: drivingLicenceValid,
  cin: cinValid,
  llpin: llpinValid,
  tan: tanValid,
  din: dinValid,
  iec: iecValid,
  utr: utrValid,
  landline: landlineValid,
  pincode: pincodeValid,
  dob: dobValid,
  name: nameValid,
  address: addressValid,
});

// Exposed for parity with the new package's helper.
export { normalizeDigits };
