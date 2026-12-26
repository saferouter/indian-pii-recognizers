import { asciiDigits } from '../core/normalization.js';
import { candidateSpans } from '../core/digit-runs.js';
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

// The regex consumes the whole digit run (13+ digits, separators allowed
// between digits, run-maximal, no upper length limit — the single greedy
// repetition scans linearly, like the bank pattern) instead of stopping
// before a following number: `4111 1111 1111 1111 12/27` used to either
// absorb the expiry into an 18-digit match (Luhn fails) or miss the card
// outright, and a finite bound would re-hide the card whenever a longer
// digit sequence follows. The `narrow` hook re-finds the card inside the
// run: the shortest card-length prefix that ends at a group boundary and
// passes Luhn wins.
const CARD_MIN_DIGITS = 13;
const CARD_MAX_DIGITS = 19;

function narrowCard(raw, match) {
  for (const [from, to] of candidateSpans(raw, 0, CARD_MIN_DIGITS, CARD_MAX_DIGITS)) {
    const text = match.text.slice(match.start + from, match.start + to);
    if (luhnValid(text)) {
      return { start: match.start + from, end: match.start + to };
    }
  }
  return null;
}

registerRecognizer({
  id: 'credit_card',
  entityType: 'CREDIT_CARD',
  category: 'financial',
  region: 'GLOBAL',
  countries: [],
  sensitivity: 'high',
  description: 'Payment card number (Luhn checked)',
  regex: /(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){12,}(?![ -]?[0-9])(?![A-Za-z0-9])/g,
  placeholder: '<CREDIT_CARD>',
  priority: 20,
  checksumValidated: true,
  aliases: ['creditcard'],
  validator: luhnValid,
  canonicalizer: asciiDigits,
  narrow: narrowCard,
});
