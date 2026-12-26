import { registerRecognizer } from '../registry/registry.js';

registerRecognizer({
  id: 'email',
  entityType: 'EMAIL_ADDRESS',
  category: 'contact',
  region: 'GLOBAL',
  countries: [],
  sensitivity: 'medium',
  description: 'Email address',
  regex: /[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g,
  placeholder: '<EMAIL_ADDRESS>',
  priority: 10,
  requiresAt: true,
  canonicalizer: (raw) => String(raw).toLowerCase(),
});
