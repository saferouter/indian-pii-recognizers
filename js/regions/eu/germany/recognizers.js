// Germany Steuer-Identifikationsnummer (IdNr) recognizer.
import { registerRecognizer } from '../../../registry/registry.js';

const STEUER_ID_RE = /(?<![A-Za-z0-9])[0-9](?:[ .]?[0-9]){10}(?![A-Za-z0-9])(?![ .]?[0-9])/g;

const compact = (value) => String(value).trim().replace(/[ .]/g, '');

export function steuerIdCheckDigit(first10) {
  const digits = String(first10);
  if (digits.length !== 10 || !/^[0-9]{10}$/.test(digits)) {
    throw new RangeError('Steuer-ID check digit needs ten digits');
  }
  let product = 10;
  for (const ch of digits) {
    const total = ((Number(ch) + product) % 10) || 10;
    product = (total * 2) % 11;
  }
  const check = 11 - product;
  return check === 10 ? 0 : check;
}

export function steuerIdValid(value) {
  const s = compact(value);
  if (!/^[0-9]{11}$/.test(s) || s[0] === '0') return false;
  const first10 = s.slice(0, 10);
  const counts = new Map();
  for (const ch of first10) counts.set(ch, (counts.get(ch) || 0) + 1);
  const repeated = Array.from(counts.entries()).filter(([, count]) => count > 1);
  if (repeated.length !== 1) return false;
  const [repeatedDigit, count] = repeated[0];
  if (count !== 2 && count !== 3) return false;
  if (count === 3 && first10.includes(repeatedDigit.repeat(3))) return false;
  return steuerIdCheckDigit(first10) === Number(s[10]);
}

registerRecognizer({
  id: 'steuer_id',
  entityType: 'DE_STEUER_ID',
  category: 'tax_business',
  region: 'EU',
  countries: ['DE'],
  sensitivity: 'high',
  description: 'German Steuer-Identifikationsnummer (IdNr, ISO 7064 MOD 11,10 checked)',
  regex: STEUER_ID_RE,
  placeholder: '<DE_STEUER_ID>',
  priority: 500,
  checksumValidated: true,
  validator: steuerIdValid,
  canonicalizer: compact,
});
