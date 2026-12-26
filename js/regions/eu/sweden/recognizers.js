// Sweden personnummer recognizer.
import { validDate } from '../dates.js';
import { luhnValid } from '../../../global/credit_card.js';
import { registerRecognizer } from '../../../registry/registry.js';

export function personnummerValid(value) {
  const s = String(value).trim();
  let digits10;
  if (/^(?:19|20)[0-9]{6}[-+]?[0-9]{4}$/.test(s)) {
    const compact = s.replace(/[-+]/g, '');
    const year = Number(compact.slice(0, 4));
    const month = Number(compact.slice(4, 6));
    const day = Number(compact.slice(6, 8));
    if (!validDate(year, month, day)) return false;
    digits10 = compact.slice(2);
  } else if (/^[0-9]{6}[-+][0-9]{4}$/.test(s)) {
    const compact = s.replace(/[-+]/g, '');
    const year2 = Number(compact.slice(0, 2));
    const month = Number(compact.slice(2, 4));
    let day = Number(compact.slice(4, 6));
    if (day >= 61 && day <= 91) day -= 60;
    if (!(month >= 1 && month <= 12 && day >= 1 && day <= 31)) return false;
    let possible = false;
    for (const century of [1900, 2000]) {
      if (validDate(century + year2, month, day)) { possible = true; break; }
    }
    if (!possible) return false;
    digits10 = compact;
  } else {
    return false;
  }
  return luhnValid(digits10);
}

registerRecognizer({
  id: 'personnummer',
  entityType: 'SE_PERSONNUMMER',
  category: 'identity',
  region: 'EU',
  countries: ['SE'],
  sensitivity: 'high',
  description: 'Swedish personnummer (birth date and Luhn checksum validated)',
  regex: /(?<![A-Za-z0-9])(?:(?:19|20)[0-9]{6}[-+]?[0-9]{4}|[0-9]{6}[-+][0-9]{4})(?![A-Za-z0-9])/g,
  placeholder: '<SE_PERSONNUMMER>',
  priority: 90,
  checksumValidated: true,
  validator: personnummerValid,
  canonicalizer: (raw) => String(raw).trim().replace(/[-+]/g, ''),
});
