// Italy Codice Fiscale recognizer.
import { registerRecognizer } from '../../../registry/registry.js';

const CF_RE = /(?<![A-Za-z0-9])[A-Za-z]{6}[0-9]{2}[ABCDEHLMPRSTabcdehlmprst][0-9]{2}[A-Za-z][0-9]{3}[A-Za-z](?![A-Za-z0-9])/g;
const MONTH_LETTERS = 'ABCDEHLMPRST';
const ODD = {
  0: 1, 1: 0, 2: 5, 3: 7, 4: 9, 5: 13, 6: 15, 7: 17, 8: 19, 9: 21,
  A: 1, B: 0, C: 5, D: 7, E: 9, F: 13, G: 15, H: 17, I: 19, J: 21,
  K: 2, L: 4, M: 18, N: 20, O: 11, P: 3, Q: 6, R: 8, S: 12, T: 14,
  U: 16, V: 10, W: 22, X: 25, Y: 24, Z: 23,
};

export function codiceFiscaleCheckChar(first15) {
  const s = String(first15).trim().toUpperCase();
  if (s.length !== 15 || !/^[A-Z0-9]{15}$/.test(s)) {
    throw new RangeError('Codice Fiscale check character needs 15 alphanumerics');
  }
  let total = 0;
  for (let i = 0; i < s.length; i += 1) {
    const ch = s[i];
    if (i % 2 === 0) total += ODD[ch];
    else total += /^[0-9]$/.test(ch) ? Number(ch) : ch.charCodeAt(0) - 65;
  }
  return String.fromCharCode(65 + (total % 26));
}

export function codiceFiscaleValid(value) {
  const s = String(value).trim().toUpperCase();
  if (!/^[A-Z]{6}[0-9]{2}[ABCDEHLMPRST][0-9]{2}[A-Z][0-9]{3}[A-Z]$/.test(s)) return false;
  const day = Number(s.slice(9, 11));
  if (!((day >= 1 && day <= 31) || (day >= 41 && day <= 71))) return false;
  return codiceFiscaleCheckChar(s.slice(0, 15)) === s[15];
}

registerRecognizer({
  id: 'codice_fiscale',
  entityType: 'IT_CODICE_FISCALE',
  category: 'tax_business',
  region: 'EU',
  countries: ['IT'],
  sensitivity: 'high',
  description: 'Italian Codice Fiscale (16 characters, check character validated)',
  regex: CF_RE,
  placeholder: '<IT_CODICE_FISCALE>',
  priority: 520,
  checksumValidated: true,
  validator: codiceFiscaleValid,
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});
