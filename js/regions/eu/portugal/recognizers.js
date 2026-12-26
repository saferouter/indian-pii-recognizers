// Portugal NIF (Número de Identificação Fiscal) recognizer.
import { registerRecognizer } from '../../../registry/registry.js';

export function nifValid(value) {
  const s = String(value).trim();
  if (!/^[1235689][0-9]{8}$/.test(s)) return false;
  const weights = [9, 8, 7, 6, 5, 4, 3, 2];
  let total = 0;
  for (let i = 0; i < 8; i += 1) total += Number(s[i]) * weights[i];
  let check = 11 - (total % 11);
  if (check >= 10) check = 0;
  return check === Number(s[8]);
}

registerRecognizer({
  id: 'nif',
  entityType: 'PT_NIF',
  category: 'tax_business',
  region: 'EU',
  countries: ['PT'],
  sensitivity: 'high',
  description: 'Portuguese Número de Identificação Fiscal (mod-11 check digit validated)',
  regex: /(?<![0-9])[1235689][0-9]{8}(?![0-9])/g,
  placeholder: '<PT_NIF>',
  priority: 570,
  checksumValidated: true,
  validator: nifValid,
  canonicalizer: (raw) => String(raw).trim(),
});
