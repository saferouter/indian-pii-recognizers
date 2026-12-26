// @saferouter/pii-recognizers — browser-native, dependency-free ESM entry point.
//
// Importing this module registers the global, Indian, US, Singapore and
// European country recognizers, exposes the unified API as named exports and
// attaches the same namespace to globalThis.SR for browser/classic use.

import './global/index.js';
import './regions/index.js';

import {
  CONTEXT_WINDOW,
  NEGATIVE_CONTEXT_LOOKBEHIND,
  hasKeywordMatch,
} from './core/context.js';
import {
  asciiDigits,
  collapseWhitespace,
  normalizeDigits,
  stripWhitespace,
} from './core/normalization.js';
import {
  canonicalize,
  countMatches,
  detect,
  getRecognizer,
  getRecognizers,
  knownCountries,
  knownRegions,
  redact,
  selectRecognizers,
} from './core/engine.js';
import { TAXONOMY } from './core/taxonomy-data.js';
import {
  VALID_CATEGORIES,
  VALID_REGIONS,
  allRecognizers,
  recognizerById,
  registerRecognizer,
} from './registry/registry.js';
import {
  verhoeffValid,
  verhoeffCheckDigit,
  luhnCheckDigit,
  gstinValid,
  gstinCheckChar,
  panValid,
  ifscValid,
  passportValid,
  voterIdValid,
  drivingLicenceValid,
  cinValid,
  llpinValid,
  tanValid,
  dinValid,
  iecValid,
  utrValid,
  landlineValid,
  pincodeValid,
  abhaValid,
  abhaAddressValid,
  dobValid,
  nameValid,
  addressValid,
  VALIDATORS,
} from './regions/india/validators.js';
import { luhnValid } from './global/credit_card.js';
import {
  configureDob,
  dobConfig,
  dobDateValid,
  parseDateOfBirth,
  resetDobConfig,
} from './global/dob.js';
import { IBAN_LENGTHS, IBAN_COUNTRIES, ibanValid } from './global/iban.js';
import { nricValid, uenValid } from './regions/singapore/recognizers.js';

export {
  CONTEXT_WINDOW,
  NEGATIVE_CONTEXT_LOOKBEHIND,
  TAXONOMY,
  VALID_CATEGORIES,
  VALID_REGIONS,
  VALIDATORS,
  IBAN_LENGTHS,
  IBAN_COUNTRIES,
  asciiDigits,
  canonicalize,
  collapseWhitespace,
  configureDob,
  countMatches,
  detect,
  dobConfig,
  dobDateValid,
  getRecognizer,
  getRecognizers,
  gstinCheckChar,
  gstinValid,
  hasKeywordMatch,
  ibanValid,
  knownCountries,
  knownRegions,
  luhnCheckDigit,
  panValid,
  ifscValid,
  passportValid,
  voterIdValid,
  drivingLicenceValid,
  cinValid,
  llpinValid,
  tanValid,
  dinValid,
  iecValid,
  utrValid,
  landlineValid,
  pincodeValid,
  abhaValid,
  abhaAddressValid,
  dobValid,
  nameValid,
  addressValid,
  nricValid,
  normalizeDigits,
  parseDateOfBirth,
  redact,
  recognizerById,
  registerRecognizer,
  resetDobConfig,
  selectRecognizers,
  stripWhitespace,
  uenValid,
  verhoeffCheckDigit,
  verhoeffValid,
};

const SR = (globalThis.SR = globalThis.SR || {});
const specs = allRecognizers();
const placeholders = {};
const entityTypes = {};
const entityCategories = {};
for (const spec of [...specs].sort((a, b) => a.id.localeCompare(b.id))) {
  placeholders[spec.id] = spec.placeholder;
  entityTypes[spec.id] = spec.entityType;
  entityCategories[spec.id] = spec.category;
}

const cloneRegex = (re) => new RegExp(re.source, re.flags);
const REGEX = {};
for (const spec of specs) {
  Object.defineProperty(REGEX, spec.id, {
    enumerable: true,
    get() { return cloneRegex(spec.regex); },
  });
}
Object.freeze(REGEX);

const PUBLIC = {
  CLASSES: Object.freeze(specs.map((spec) => spec.id)),
  PLACEHOLDERS: Object.freeze(placeholders),
  ENTITY_TYPES: Object.freeze(entityTypes),
  ENTITY_CATEGORIES: Object.freeze(entityCategories),
  RECOGNIZERS: Object.freeze(Object.fromEntries(specs.map((spec) => [spec.id, Object.freeze({
    dataClass: spec.id,
    class: spec.id,
    entityType: spec.entityType,
    entity_type: spec.entityType,
    category: spec.category,
    region: spec.region,
    countries: Object.freeze(Array.from(spec.countries)),
    sensitivity: spec.sensitivity,
    description: spec.description,
    placeholder: spec.placeholder,
    priority: spec.priority,
    aliases: Object.freeze(Array.from(spec.aliases)),
    contextRequired: spec.contextRequired,
    context_required: spec.contextRequired,
    checksumValidated: spec.checksumValidated,
    checksum_validated: spec.checksumValidated,
    isBusinessIdentifier: spec.isBusinessIdentifier,
    is_business_identifier: spec.isBusinessIdentifier,
    contextKeywords: spec.contextKeywords,
    negativeContext: spec.negativeContext,
    get regex() { return cloneRegex(spec.regex); },
    validator: spec.validator,
    get canonicalizer() { return spec.canonicalizer; },
  })]))),
  REGEX,
  detect,
  redact,
  recognizerById,
  registerRecognizer,
  countMatches,
  getRecognizers,
  getRecognizer,
  selectRecognizers,
  canonicalize,
  normalizeDigits,
  asciiDigits,
  stripWhitespace,
  collapseWhitespace,
  configureDob,
  dobConfig,
  dobDateValid,
  parseDateOfBirth,
  resetDobConfig,
  knownRegions,
  knownCountries,
  hasKeywordMatch,
  verhoeffValid,
  verhoeffCheckDigit,
  luhnValid,
  luhnCheckDigit,
  gstinValid,
  gstinCheckChar,
  ibanValid,
  nricValid,
  uenValid,
  panValid,
  ifscValid,
  passportValid,
  voterIdValid,
  drivingLicenceValid,
  cinValid,
  llpinValid,
  tanValid,
  dinValid,
  iecValid,
  utrValid,
  landlineValid,
  pincodeValid,
  abhaValid,
  abhaAddressValid,
  dobValid,
  nameValid,
  addressValid,
  validMatch(className, raw) {
    const spec = specs.find((item) => item.id === className || item.aliases.includes(className));
    if (!spec) return false;
    return spec.validator ? Boolean(spec.validator(raw)) : true;
  },
};

for (const [key, value] of Object.entries(PUBLIC)) SR[key] = value;

export default SR;
