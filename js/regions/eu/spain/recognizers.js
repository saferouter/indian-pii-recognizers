// Spain DNI and NIE recognizers.
import { registerRecognizer } from '../../../registry/registry.js';

const LETTERS = 'TRWAGMYFPDXBNJZSQVHLCKE';

export function dniValid(value) {
  const s = String(value).trim().toUpperCase();
  if (!/^[0-9]{8}[A-Z]$/.test(s)) return false;
  return LETTERS[Number(s.slice(0, 8)) % 23] === s[8];
}

export function nieValid(value) {
  const s = String(value).trim().toUpperCase();
  if (!/^[XYZ][0-9]{7}[A-Z]$/.test(s)) return false;
  const prefix = { X: '0', Y: '1', Z: '2' }[s[0]];
  return LETTERS[Number(prefix + s.slice(1, 8)) % 23] === s[8];
}

registerRecognizer({
  id: 'dni',
  entityType: 'ES_DNI',
  category: 'identity',
  region: 'EU',
  countries: ['ES'],
  sensitivity: 'high',
  description: 'Spanish Documento Nacional de Identidad (mod-23 letter checked)',
  regex: /(?<![A-Za-z0-9])[0-9]{8}[A-Za-z](?![A-Za-z0-9])/g,
  placeholder: '<ES_DNI>',
  priority: 530,
  checksumValidated: true,
  validator: dniValid,
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});

registerRecognizer({
  id: 'nie',
  entityType: 'ES_NIE',
  category: 'identity',
  region: 'EU',
  countries: ['ES'],
  sensitivity: 'high',
  description: 'Spanish Número de Identidad de Extranjero (mod-23 letter checked)',
  regex: /(?<![A-Za-z0-9])[XYZxyz][0-9]{7}[A-Za-z](?![A-Za-z0-9])/g,
  placeholder: '<ES_NIE>',
  priority: 532,
  checksumValidated: true,
  validator: nieValid,
  canonicalizer: (raw) => String(raw).trim().toUpperCase(),
});
