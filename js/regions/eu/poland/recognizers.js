// Poland PESEL recognizer.
import { validDate } from '../dates.js';
import { registerRecognizer } from '../../../registry/registry.js';

const WEIGHTS = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3];

export function peselValid(value) {
  const s = String(value).trim();
  if (!/^[0-9]{11}$/.test(s)) return false;
  let total = 0;
  for (let i = 0; i < 10; i += 1) total += Number(s[i]) * WEIGHTS[i];
  const check = (10 - (total % 10)) % 10;
  if (check !== Number(s[10])) return false;
  const monthRaw = Number(s.slice(2, 4));
  let century;
  let month;
  if (monthRaw >= 1 && monthRaw <= 12) { century = 1900; month = monthRaw; }
  else if (monthRaw >= 21 && monthRaw <= 32) { century = 2000; month = monthRaw - 20; }
  else if (monthRaw >= 41 && monthRaw <= 52) { century = 2100; month = monthRaw - 40; }
  else if (monthRaw >= 61 && monthRaw <= 72) { century = 2200; month = monthRaw - 60; }
  else if (monthRaw >= 81 && monthRaw <= 92) { century = 1800; month = monthRaw - 80; }
  else return false;
  const year = century + Number(s.slice(0, 2));
  const day = Number(s.slice(4, 6));
  return validDate(year, month, day);
}

registerRecognizer({
  id: 'pesel',
  entityType: 'PL_PESEL',
  category: 'identity',
  region: 'EU',
  countries: ['PL'],
  sensitivity: 'high',
  description: 'Polish PESEL (checksum and encoded birth date validated)',
  regex: /(?<![0-9])[0-9]{11}(?![0-9])/g,
  placeholder: '<PL_PESEL>',
  priority: 550,
  checksumValidated: true,
  validator: peselValid,
  canonicalizer: (raw) => String(raw).trim(),
});
