// Region-independent text normalisation shared by every recognizer.

const DIGIT_RANGES = [
  [0x0660, 0x0669], // Arabic-Indic
  [0x06f0, 0x06f9], // Extended Arabic-Indic
  [0x0966, 0x096f], // Devanagari
  [0x09e6, 0x09ef], // Bengali
  [0x0a66, 0x0a6f], // Gurmukhi
  [0x0ae6, 0x0aef], // Gujarati
  [0x0b66, 0x0b6f], // Oriya
  [0x0be6, 0x0bef], // Tamil
  [0x0c66, 0x0c6f], // Telugu
  [0x0ce6, 0x0cef], // Kannada
  [0x0d66, 0x0d6f], // Malayalam
  [0xff10, 0xff19], // Fullwidth
];

const DIGIT_MAP = Object.create(null);
for (const [base] of DIGIT_RANGES) {
  for (let digit = 0; digit <= 9; digit += 1) {
    DIGIT_MAP[base + digit] = String.fromCharCode(48 + digit);
  }
}

const DIGIT_CLASS =
  '\\u0660-\\u0669\\u06F0-\\u06F9\\u0966-\\u096F\\u09E6-\\u09EF' +
  '\\u0A66-\\u0A6F\\u0AE6-\\u0AEF\\u0B66-\\u0B6F\\u0BE6-\\u0BEF' +
  '\\u0C66-\\u0C6F\\u0CE6-\\u0CEF\\u0D66-\\u0D6F\\uFF10-\\uFF19';
const DIGIT_RE = new RegExp(`[${DIGIT_CLASS}]`, 'g');

export function normalizeDigits(text) {
  return String(text).replace(DIGIT_RE, (ch) => DIGIT_MAP[ch.charCodeAt(0)] || ch);
}

export function asciiDigits(value) {
  return String(value).replace(/\D/g, '');
}

export function stripWhitespace(value) {
  // ECMAScript String.prototype.trim() is the shared whitespace contract.
  return String(value).trim();
}

export function collapseWhitespace(value) {
  return stripWhitespace(value).replace(/\s+/g, ' ');
}
