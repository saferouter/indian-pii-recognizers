import { asciiDigits } from '../core/normalization.js';
import { registerRecognizer } from '../registry/registry.js';

registerRecognizer({
  id: 'phone',
  entityType: 'PHONE_NUMBER',
  category: 'contact',
  region: 'GLOBAL',
  countries: [],
  sensitivity: 'medium',
  description: 'International phone number in E.164 form',
  regex: /(?<![A-Za-z0-9])\+[1-9](?:[ -]?[0-9]){6,14}(?![A-Za-z0-9])/g,
  placeholder: '<PHONE_NUMBER>',
  priority: 600,
  validator: (raw) => {
    const n = asciiDigits(raw).length;
    return n >= 7 && n <= 15;
  },
  canonicalizer: asciiDigits,
});
