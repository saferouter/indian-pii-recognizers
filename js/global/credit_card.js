import { asciiDigits } from '../core/normalization.js';
import { registerRecognizer } from '../registry/registry.js';

export function luhnValid(value) {
  const digits = asciiDigits(value);
  if (!digits) return false;
  let total = 0;
  for (let i = 0; i < digits.length; i += 1) {
    let d = Number(digits[digits.length - 1 - i]);
    if (i % 2 === 1) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    total += d;
  }
  return total % 10 === 0;
}

registerRecognizer({
  id: 'credit_card',
  entityType: 'CREDIT_CARD',
  category: 'financial',
  region: 'GLOBAL',
  countries: [],
  sensitivity: 'high',
  description: 'Payment card number (Luhn checked)',
  regex: /(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){12,18}(?![A-Za-z0-9])(?![ -]?[0-9])/g,
  placeholder: '<CREDIT_CARD>',
  priority: 20,
  checksumValidated: true,
  aliases: ['creditcard'],
  validator: luhnValid,
  canonicalizer: asciiDigits,
});
