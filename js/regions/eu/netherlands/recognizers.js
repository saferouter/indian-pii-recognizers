// Netherlands BSN (burgerservicenummer) recognizer.
import { registerRecognizer } from '../../../registry/registry.js';

export function bsnValid(value) {
  const s = String(value).trim();
  if (!/^[0-9]{9}$/.test(s) || s[0] === '0') return false;
  const weights = [9, 8, 7, 6, 5, 4, 3, 2];
  let total = 0;
  for (let i = 0; i < 8; i += 1) total += Number(s[i]) * weights[i];
  total -= Number(s[8]);
  return total % 11 === 0;
}

registerRecognizer({
  id: 'bsn',
  entityType: 'NL_BSN',
  category: 'identity',
  region: 'EU',
  countries: ['NL'],
  sensitivity: 'high',
  description: 'Dutch Burgerservicenummer (11-test checksum validated)',
  regex: /(?<![0-9])[1-9][0-9]{8}(?![0-9])/g,
  placeholder: '<NL_BSN>',
  priority: 540,
  checksumValidated: true,
  validator: bsnValid,
  canonicalizer: (raw) => String(raw).trim(),
});
