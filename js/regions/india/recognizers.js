// Indian identifier recognizer declarations. All pre-existing Indian rules are
// preserved with their shapes, validators, context rules and priority order.

import { hasKeywordMatch } from '../../core/context.js';
import { registerRecognizer } from '../../registry/registry.js';
import { REGEX, REGEX_SOURCE, CONTEXT_KEYWORDS, NEGATIVE_CONTEXT, DOCUMENTATION_CONTEXT, INVALID_FALLBACK_CONTEXT, CONTEXT_REQUIRED, PLACEHOLDERS, PAN_HOLDERS } from './patterns.js';
import { candidateSpans } from '../../core/digit-runs.js';
import { VALIDATORS, canonicalize, luhnValidDigits } from './validators.js';

const INDIA_SPECS = [
  ['aadhaar', 'IN_AADHAAR', 'identity', 'high', 100, 'Aadhaar UID (Verhoeff checked)'],
  ['gstin', 'IN_GSTIN', 'tax_business', 'medium', 110, 'GST identification number (mod-36 checked)'],
  ['iec', 'IN_IEC', 'tax_business', 'medium', 120, 'Import Export Code (context required)'],
  ['pan', 'IN_PAN', 'tax_business', 'high', 130, 'Permanent Account Number'],
  ['abha_address', 'IN_ABHA_ADDRESS', 'healthcare', 'high', 140, 'ABHA address (name@abdm / @sbx)'],
  ['upi', 'IN_UPI', 'financial', 'high', 150, 'UPI ID / VPA'],
  ['landline', 'IN_LANDLINE', 'contact', 'medium', 160, 'Indian landline number (context required)'],
  ['mobile91', 'IN_MOBILE91', 'contact', 'medium', 170, '+91-prefixed Indian mobile number'],
  ['mobile', 'IN_MOBILE', 'contact', 'medium', 180, 'Bare Indian mobile number'],
  ['abha', 'IN_ABHA', 'healthcare', 'high', 190, 'ABHA / Health ID number'],
  ['ifsc', 'IN_IFSC', 'financial', 'medium', 200, 'IFSC bank branch code'],
  ['passport', 'IN_PASSPORT', 'identity', 'high', 210, 'Indian passport number'],
  ['voter_id', 'IN_VOTER_ID', 'identity', 'high', 220, 'Voter ID / EPIC number'],
  ['driving_licence', 'IN_DRIVING_LICENCE', 'identity', 'high', 230, 'Indian driving licence number'],
  ['cin', 'IN_CIN', 'tax_business', 'medium', 240, 'Corporate Identification Number (MCA)'],
  ['llpin', 'IN_LLPIN', 'tax_business', 'medium', 250, 'LLP Identification Number (MCA)'],
  ['tan', 'IN_TAN', 'tax_business', 'medium', 260, 'Tax Deduction and Collection Account Number'],
  ['din', 'IN_DIN', 'tax_business', 'medium', 270, 'Director Identification Number (context required)'],
  ['address', 'IN_ADDRESS', 'personal', 'high', 290, 'Indian residential address (heuristic, context required)'],
  ['pincode', 'IN_PINCODE', 'personal', 'low', 300, 'Indian postal PIN code (context required)'],
  ['name', 'IN_NAME', 'personal', 'medium', 310, 'Indian person name (heuristic, context required)'],
  ['utr', 'IN_UTR', 'financial', 'high', 320, 'Financial transaction reference / UTR (context required)'],
  ['bank', 'IN_BANK', 'financial', 'high', 900, 'Indian bank account number'],
];

const CHECKSUM = new Set(['aadhaar', 'gstin']);
const BUSINESS = new Set(['gstin', 'iec', 'cin', 'llpin', 'tan']);
const REQUIRES_AT = new Set(['upi', 'abha_address']);

const AADHAAR_FULL = new RegExp(`^(?:${REGEX_SOURCE.aadhaar})$`);
const CARD_FULL = /^(?:(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){12,18}(?![A-Za-z0-9])(?![ -]?[0-9]))$/;

// Digit-run identifiers whose regex deliberately over-matches the whole
// run (see core/digit-runs.js): the narrow hook re-finds the identifier
// inside the run so a trailing glued number (expiry, CVV, issue year)
// neither hides the identifier nor becomes part of it.
function narrowFixedLength(raw, match, digitLengths, longestFirst, validate) {
  for (const [from, to] of candidateSpans(raw, 0, digitLengths[0], digitLengths[1], longestFirst)) {
    const text = match.text.slice(match.start + from, match.start + to);
    if (validate(text)) {
      return { start: match.start + from, end: match.start + to };
    }
  }
  return null;
}

const NARROW = {
  aadhaar: (raw, match) =>
    narrowFixedLength(raw, match, [12, 12], false, VALIDATORS.aadhaar),
  // The 16-digit legacy ABHA form subsumes its 14-digit prefix, so the
  // longest valid form wins.
  abha: (raw, match) =>
    narrowFixedLength(raw, match, [14, 16], true, VALIDATORS.abha),
  // Bare mobiles have no validator hook; the shape (10 digits, [6-9]
  // start) is pinned by the regex and the count by the narrow range.
  mobile: (raw, match) => narrowFixedLength(raw, match, [10, 10], false, () => true),
};

function narrowMobile91(raw, match) {
  // The +91 prefix is part of the match; the 10 mobile digits after it are
  // found inside the run (exactly one candidate has that count).
  const prefix = raw.match(/^\+91(?:-|\s)?/);
  const prefixEnd = prefix ? prefix[0].length : 0;
  const candidates = candidateSpans(raw, prefixEnd, 10, 10);
  if (!candidates.length) return null;
  return { start: match.start, end: match.start + candidates[0][1] };
}

function panStrength(raw, window) {
  if (raw.length >= 4 && PAN_HOLDERS.includes(raw[3].toUpperCase())) return 'strong';
  if (hasKeywordMatch(CONTEXT_KEYWORDS.pan, window)) return 'strong';
  return 'weak';
}

function ifscStrength(raw, window) {
  if (raw.slice(0, 4) === raw.slice(0, 4).toUpperCase()) return 'strong';
  if (hasKeywordMatch(CONTEXT_KEYWORDS.ifsc, window)) return 'strong';
  return 'weak';
}

function bankDisqualified(raw, window) {
  if (hasKeywordMatch(CONTEXT_KEYWORDS.bank, window)) return false;
  if (AADHAAR_FULL.test(raw) && !VALIDATORS.aadhaar(raw)
      && hasKeywordMatch(INVALID_FALLBACK_CONTEXT.aadhaar, window)) return true;
  if (CARD_FULL.test(raw) && !luhnValidDigits(raw)
      && hasKeywordMatch(INVALID_FALLBACK_CONTEXT.creditcard, window)) return true;
  return false;
}

for (const [id, entityType, category, sensitivity, priority, description] of INDIA_SPECS) {
  const spec = {
    id,
    entityType,
    category,
    region: 'IN',
    countries: ['IN'],
    sensitivity,
    description,
    regex: REGEX[id],
    placeholder: PLACEHOLDERS[id],
    priority,
    checksumValidated: CHECKSUM.has(id),
    contextRequired: CONTEXT_REQUIRED.includes(id),
    contextKeywords: CONTEXT_KEYWORDS[id] || [],
    negativeContext: NEGATIVE_CONTEXT[id] || [],
    validator: VALIDATORS[id] || null,
    canonicalizer: (raw) => canonicalize(id, raw),
    requiresAt: REQUIRES_AT.has(id),
    isBusinessIdentifier: BUSINESS.has(id),
  };
  if (id === 'ifsc') {
    spec.negativeExempt = (raw) => raw.slice(0, 4) === raw.slice(0, 4).toUpperCase();
    spec.strengthFn = ifscStrength;
  }
  if (id === 'pan') {
    spec.documentationContext = DOCUMENTATION_CONTEXT.pan;
    spec.documentationPredicate = (raw) => raw.length >= 4 && !PAN_HOLDERS.includes(raw[3].toUpperCase());
    spec.strengthFn = panStrength;
  }
  if (id === 'bank') spec.disqualifiedIf = bankDisqualified;
  if (NARROW[id]) spec.narrow = NARROW[id];
  if (id === 'mobile91') spec.narrow = narrowMobile91;
  registerRecognizer(spec);
}
