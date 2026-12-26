// Generic context-keyword matching and window constants.

import { collapseWhitespace } from './normalization.js';

export const CONTEXT_WINDOW = 40;
export const NEGATIVE_CONTEXT_LOOKBEHIND = 64;

// Explicit ASCII/Indic boundary class mirrors the Python context boundaries.
const BOUNDARY = 'A-Za-z0-9_\\u0900-\\u0D7F';
const HAS_LETTER = /[A-Za-z\u0900-\u0D7F]/;

const escapeRegex = (part) => part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

export function compileContextKeywords(words) {
  if (typeof words === 'string' || typeof words[Symbol.iterator] !== 'function') {
    throw new TypeError('context keywords must be an iterable of strings, not a string');
  }
  const normalized = Array.from(words, (word) => {
    if (typeof word !== 'string') throw new TypeError('context keywords must be strings');
    const value = collapseWhitespace(word);
    if (!value) throw new RangeError('context keywords must be non-empty strings');
    return value;
  });
  return normalized.map((word) => {
    const body = word.split(' ').map(escapeRegex).join('\\s+');
    return new RegExp(`(?<![${BOUNDARY}])${body}(?![${BOUNDARY}])`, 'i');
  });
}

const CACHE = new Map();

function compiled(words) {
  const key = JSON.stringify(words);
  if (!CACHE.has(key)) CACHE.set(key, compileContextKeywords(words));
  return CACHE.get(key);
}

export function hasKeywordMatch(words, window) {
  if (!window || !HAS_LETTER.test(window)) return false;
  if (!words || words.length === 0) return false;
  for (const re of compiled(Array.from(words))) {
    if (re.test(window)) return true;
  }
  return false;
}
