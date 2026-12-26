// Declaration and registration of recognizers. Country modules only supply
// specs; the core engine is never modified when a region is added.

const REGISTRY = new Map();
const ORDER = [];
export const VALID_REGIONS = Object.freeze(['GLOBAL', 'IN', 'US', 'SG', 'EU']);
export const VALID_CATEGORIES = Object.freeze([
  'identity', 'financial', 'tax_business', 'contact', 'healthcare', 'personal',
]);

export function registerRecognizer(spec) {
  if (!spec || typeof spec !== 'object') {
    throw new TypeError('registerRecognizer expects a recognizer spec object');
  }
  if (typeof spec.id !== 'string' || !spec.id) throw new TypeError('recognizer id is required');
  if (REGISTRY.has(spec.id)) throw new Error(`duplicate recognizer id: ${spec.id}`);
  if (!VALID_REGIONS.includes(spec.region)) {
    throw new Error(`unknown region for ${spec.id}: ${spec.region}`);
  }
  if (!VALID_CATEGORIES.includes(spec.category)) {
    throw new Error(`unknown category for ${spec.id}: ${spec.category}`);
  }
  const countries = Object.freeze(Array.from(spec.countries || []));
  if (spec.region !== 'GLOBAL' && countries.length === 0) {
    throw new Error(`regional recognizer ${spec.id} must declare countries`);
  }
  if (spec.region === 'GLOBAL' && spec.countries !== undefined && !Array.isArray(spec.countries)) {
    throw new TypeError(`recognizer ${spec.id}: countries must be an array`);
  }
  if (!(spec.regex instanceof RegExp)) {
    throw new TypeError(`recognizer ${spec.id} needs a RegExp`);
  }
  const normalized = Object.freeze({
    id: spec.id,
    entityType: spec.entityType,
    category: spec.category,
    region: spec.region,
    countries,
    sensitivity: spec.sensitivity || 'medium',
    description: spec.description || '',
    regex: new RegExp(spec.regex.source, spec.regex.flags.replace('g', '')),
    placeholder: spec.placeholder || `<${spec.id.toUpperCase()}>`,
    priority: Number.isFinite(spec.priority) ? spec.priority : 1000,
    checksumValidated: Boolean(spec.checksumValidated),
    contextRequired: Boolean(spec.contextRequired),
    contextKeywords: Object.freeze(Array.from(spec.contextKeywords || [])),
    negativeContext: Object.freeze(Array.from(spec.negativeContext || [])),
    negativeExempt: spec.negativeExempt || null,
    documentationContext: Object.freeze(Array.from(spec.documentationContext || [])),
    documentationPredicate: spec.documentationPredicate || null,
    disqualifiedIf: spec.disqualifiedIf || null,
    validator: spec.validator || null,
    canonicalizer: spec.canonicalizer || null,
    // Optional hook returning extra date-specific (or similar) metadata for
    // each match; merged into the result contract by the engine.
    resultExtras: spec.resultExtras || null,
    // Non-checksum validators may still vouch for the match (e.g. calendar
    // validation for dates); such classes report validated: true.
    reportsValidated: Boolean(spec.reportsValidated),
    strengthFn: spec.strengthFn || null,
    // Non-checksum validators may still vouch for the match (e.g. calendar
    // validation for dates); such classes report validated: true.
    reportsValidated: Boolean(spec.reportsValidated),
    strengthFn: spec.strengthFn || null,
    // Optional hook invoked exactly once per detect() call to resolve the
    // recognizer's effective per-call configuration; the returned (complete,
    // ideally frozen) snapshot is then passed to every hook of that
    // recognizer for the whole call, so hook-by-hook resolution can never
    // observe concurrent configuration changes.
    prepareCall: spec.prepareCall || null,
    // Optional hook that may narrow a regex match to the identifier actually
    // inside it: `narrow(raw, { start, end, text }, options)` returns
    // `{ start, end }` (absolute offsets into the same text) or a falsy
    // value to reject the match. Used by digit-run recognizers whose greedy
    // match would otherwise absorb a following number (expiry dates, CVVs).
    narrow: spec.narrow || null,
    requiresAt: Boolean(spec.requiresAt),
    isBusinessIdentifier: Boolean(spec.isBusinessIdentifier),
    aliases: Object.freeze(Array.from(spec.aliases || [])),
  });
  REGISTRY.set(spec.id, normalized);
  ORDER.push(spec.id);
  return normalized;
}

export function allRecognizers() {
  const position = new Map(ORDER.map((id, index) => [id, index]));
  return ORDER
    .map((id) => REGISTRY.get(id))
    .sort((a, b) => a.priority - b.priority || position.get(a.id) - position.get(b.id));
}

export function recognizerById(id) {
  return REGISTRY.get(id);
}

export function specMetadata(spec) {
  return {
    id: spec.id,
    entity_type: spec.entityType,
    category: spec.category,
    region: spec.region,
    countries: Array.from(spec.countries),
    sensitivity: spec.sensitivity,
    context_required: spec.contextRequired,
    checksum_validated: spec.checksumValidated,
    requires_at: spec.requiresAt,
    is_business_identifier: spec.isBusinessIdentifier,
    aliases: Array.from(spec.aliases),
    placeholder: spec.placeholder,
    description: spec.description,
    priority: spec.priority,
  };
}
