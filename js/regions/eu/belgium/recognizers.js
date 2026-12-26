// Belgium National Register Number recognizer.
import { validDate } from '../dates.js';
import { registerRecognizer } from '../../../registry/registry.js';

function validInCentury(s, century) {
  const year = century + Number(s.slice(0, 2));
  const month = Number(s.slice(2, 4));
  const day = Number(s.slice(4, 6));
  if (!validDate(year, month, day)) return false;
  let base = s.slice(0, 9);
  if (century >= 2000) base = `2${base}`;
  const expected = 97 - (Number(base) % 97);
  return expected === Number(s.slice(9, 11));
}

export function nationalRegisterNumberValid(value) {
  const s = String(value).trim();
  if (!/^[0-9]{11}$/.test(s)) return false;
  return validInCentury(s, 1900) || validInCentury(s, 2000);
}

registerRecognizer({
  id: 'national_register_number',
  entityType: 'BE_NATIONAL_REGISTER_NUMBER',
  category: 'identity',
  region: 'EU',
  countries: ['BE'],
  sensitivity: 'high',
  description: 'Belgian National Register Number (birth date and mod-97 check validated)',
  regex: /(?<![0-9])[0-9]{11}(?![0-9])/g,
  placeholder: '<BE_NATIONAL_REGISTER_NUMBER>',
  priority: 580,
  checksumValidated: true,
  validator: nationalRegisterNumberValid,
  canonicalizer: (raw) => String(raw).trim(),
});
