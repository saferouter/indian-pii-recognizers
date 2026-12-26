// Finland HETU (henkilötunnus) recognizer.
import { validDate } from '../dates.js';
import { registerRecognizer } from '../../../registry/registry.js';

const CHECK_CHARS = '0123456789ABCDEFHJKLMNPRSTUVWXY';
const CENTURIES = {
  '+': 1800,
  '-': 1900, Y: 1900, X: 1900, W: 1900, V: 1900, U: 1900,
  A: 2000, B: 2000, C: 2000, D: 2000, E: 2000, F: 2000,
};

export function hetuValid(value) {
  const s = String(value).trim().toUpperCase();
  if (!/^[0-3][0-9][0-1][0-9][0-9]{2}[+\-A-FYXWVU][0-9]{3}[0-9A-Y]$/.test(s)) return false;
  const century = CENTURIES[s[6]];
  const day = Number(s.slice(0, 2));
  const month = Number(s.slice(2, 4));
  const year2 = Number(s.slice(4, 6));
  if (!validDate(century + year2, month, day)) return false;
  const number = Number(s.slice(0, 6) + s.slice(7, 10));
  return CHECK_CHARS[number % 31] === s[10];
}

registerRecognizer({
  id: 'hetu',
  entityType: 'FI_HETU',
  category: 'identity',
  region: 'EU',
  countries: ['FI'],
  sensitivity: 'high',
  description: 'Finnish henkilötunnus / HETU (date and mod-31 control character validated)',
  regex: /(?<![A-Za-z0-9])[0-3][0-9][0-1][0-9][0-9]{2}[+\-A-Fa-fYXWVUyxwvu][0-9]{3}[0-9A-Za-z](?![A-Za-z0-9])/g,
  placeholder: '<FI_HETU>',
  priority: 560,
  checksumValidated: true,
  validator: hetuValid,
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});
