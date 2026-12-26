// France NIR (numéro de sécurité sociale) recognizer.
import { registerRecognizer } from '../../../registry/registry.js';

const NIR_RE = /(?<![A-Za-z0-9])[12][ ]?[0-9]{2}[ ]?[0-9]{2}[ ]?(?:2[ABab]|[0-9]{2})[ ]?[0-9]{3}[ ]?[0-9]{3}[ ]?[0-9]{2}(?![A-Za-z0-9])/g;
const compact = (value) => String(value).trim().replace(/[ .]/g, '').toUpperCase();

export function nirKey(body13) {
  const body = String(body13).toUpperCase();
  if (body.length !== 13 || !/^[0-9]{5}(?:[0-9]{2}|2[AB])[0-9]{6}$/.test(body)) {
    throw new RangeError('NIR body must have 13 characters');
  }
  const numeric = body.replace('2A', '19').replace('2B', '18');
  const key = 97n - (BigInt(numeric) % 97n);
  return String(key).padStart(2, '0');
}

export function nirValid(value) {
  const s = compact(value);
  if (!/^[12][0-9]{4}(?:[0-9]{2}|2[AB])[0-9]{6}[0-9]{2}$/.test(s)) return false;
  const month = Number(s.slice(3, 5));
  if (!((month >= 1 && month <= 12) || (month >= 20 && month <= 42))) return false;
  const dept = s.slice(5, 7);
  if (dept !== '2A' && dept !== '2B') {
    if (dept === '96' || !/^[0-9]{2}$/.test(dept) || !(dept >= '01' && dept <= '99')) return false;
  }
  return nirKey(s.slice(0, 13)) === s.slice(13);
}

registerRecognizer({
  id: 'nir',
  entityType: 'FR_NIR',
  category: 'identity',
  region: 'EU',
  countries: ['FR'],
  sensitivity: 'high',
  description: 'French NIR / numéro de sécurité sociale (mod-97 key checked)',
  regex: NIR_RE,
  placeholder: '<FR_NIR>',
  priority: 15,
  checksumValidated: true,
  validator: nirValid,
  canonicalizer: compact,
});
