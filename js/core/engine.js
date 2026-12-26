// Region-independent detection engine: orchestration, overlap claiming,
// context/negative context, strength, canonicalisation, redaction, counting.

import {
  CONTEXT_WINDOW, NEGATIVE_CONTEXT_LOOKBEHIND, hasKeywordMatch,
} from './context.js';
import { normalizeDigits } from './normalization.js';
import { allRecognizers, specMetadata } from '../registry/registry.js';

export function knownRegions() {
  return ['GLOBAL', 'IN', 'US', 'SG', 'EU'];
}

export function knownCountries(recognizers = allRecognizers()) {
  const countries = new Set();
  for (const spec of recognizers) {
    if (spec.region !== 'GLOBAL') {
      for (const country of spec.countries) countries.add(country);
    }
  }
  return Array.from(countries).sort();
}

function normalizeFilter(value, label) {
  if (value === undefined || value === null) return null;
  if (typeof value === 'string') return [value];
  if (typeof value[Symbol.iterator] !== 'function') {
    throw new TypeError(`${label}: must be an iterable of names`);
  }
  return Array.from(value);
}

export function selectRecognizers(options = {}) {
  const { regions, countries, classes, includeGlobal } = options;
  const includeGlobalFlag = includeGlobal === undefined ? true : Boolean(includeGlobal);
  if (includeGlobal !== undefined && options.include_global !== undefined) {
    throw new Error('use includeGlobal, not both includeGlobal and include_global');
  }
  const effectiveGlobal = options.include_global === undefined
    ? includeGlobalFlag
    : Boolean(options.include_global);
  const all = allRecognizers();
  const knownIds = new Set(all.map((spec) => spec.id));
  const aliases = new Map();
  for (const spec of all) {
    for (const alias of spec.aliases) aliases.set(alias, spec.id);
  }
  let regionFilter = normalizeFilter(regions, 'regions');
  if (regionFilter !== null) {
    for (const region of regionFilter) {
      if (!knownRegions().includes(region)) {
        throw new Error(`unknown region: ${region}`);
      }
    }
    regionFilter = new Set(regionFilter);
  }
  let countryFilter = normalizeFilter(countries, 'countries');
  if (countryFilter !== null) {
    const validCountries = new Set(knownCountries(all));
    for (const country of countryFilter) {
      if (!validCountries.has(country)) {
        throw new Error(`unknown country: ${country}`);
      }
    }
    countryFilter = new Set(countryFilter);
  }
  let classFilter = null;
  if (classes !== undefined && classes !== null) {
    const names = normalizeFilter(classes, 'classes');
    const resolved = [];
    for (const name of names) {
      const target = aliases.get(name) || name;
      if (!knownIds.has(target)) {
        throw new Error(`unknown identifier class(es): ${name}`);
      }
      resolved.push(target);
    }
    classFilter = new Set(resolved);
  }
  const scopeRequested = regionFilter !== null || countryFilter !== null;
  const selected = [];
  for (const spec of all) {
    if (classFilter !== null && !classFilter.has(spec.id)) continue;
    if (spec.region === 'GLOBAL') {
      if (effectiveGlobal) selected.push(spec);
      continue;
    }
    if (!scopeRequested) {
      selected.push(spec);
      continue;
    }
    const regionMatch = regionFilter !== null && regionFilter.has(spec.region);
    const countryMatch = countryFilter !== null && spec.countries.some((c) => countryFilter.has(c));
    if (regionMatch || countryMatch) selected.push(spec);
  }
  return selected;
}

function overlaps(starts, ends, start, end) {
  let lo = 0;
  let hi = starts.length - 1;
  let index = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (starts[mid] <= start) { index = mid; lo = mid + 1; } else { hi = mid - 1; }
  }
  if (index >= 0 && ends[index] > start) return true;
  return index + 1 < starts.length && starts[index + 1] < end;
}

function mergeSpans(aStarts, aEnds, bStarts, bEnds) {
  const starts = [];
  const ends = [];
  let i = 0;
  let j = 0;
  while (i < aStarts.length && j < bStarts.length) {
    if (aStarts[i] <= bStarts[j]) {
      starts.push(aStarts[i]); ends.push(aEnds[i]); i += 1;
    } else {
      starts.push(bStarts[j]); ends.push(bEnds[j]); j += 1;
    }
  }
  while (i < aStarts.length) { starts.push(aStarts[i]); ends.push(aEnds[i]); i += 1; }
  while (j < bStarts.length) { starts.push(bStarts[j]); ends.push(bEnds[j]); j += 1; }
  return { starts, ends };
}

function defaultStrength(spec, window) {
  if (spec.checksumValidated) return 'strong';
  if (spec.contextKeywords.length > 0) {
    return hasKeywordMatch(spec.contextKeywords, window) ? 'strong' : 'weak';
  }
  return 'strong';
}

// A recognizer hook that needs to know where its candidate lives receives a
// match context instead of re-searching for the matched text: `start`/`end`
// are the absolute span in the normalised text, `windowStart`/`windowEnd` the
// bounds of the context window slice, and `text` the matched (digit-normalised)
// source text. Per-call recognizer options (see resolveRecognizerOptions) are
// passed to every hook as a trailing argument.
// A recognizer `narrow` hook must return a span contained within the regex
// match it refines: integer offsets, a non-empty span, and no text outside
// the original match. This keeps a future recognizer hook from accidentally
// claiming or redacting unrelated text.
function validatedNarrowedSpan(narrowed, matchStart, matchEnd, recognizerId) {
  const start = narrowed.start;
  const end = narrowed.end;
  if (
    !Number.isInteger(start)
    || !Number.isInteger(end)
    || start < matchStart
    || end > matchEnd
    || start >= end
  ) {
    throw new TypeError(
      `recognizer ${recognizerId}: narrow() returned invalid offsets ` +
      `(${start}, ${end}); expected integers within the matched span ` +
      `[${matchStart}, ${matchEnd})`
    );
  }
  return [start, end];
}

function isDisqualified(spec, raw, window, preceding, match, options) {
  if (spec.disqualifiedIf && spec.disqualifiedIf(raw, window, preceding, spec.id, match, options)) {
    return true;
  }
  if (spec.negativeContext.length > 0) {
    const positive = hasKeywordMatch(spec.contextKeywords, window);
    const exempt = spec.negativeExempt ? Boolean(spec.negativeExempt(raw)) : false;
    if (!positive && !exempt && hasKeywordMatch(spec.negativeContext, preceding)) {
      return true;
    }
  }
  if (
    spec.documentationContext.length > 0 &&
    spec.documentationPredicate &&
    spec.documentationPredicate(raw) &&
    hasKeywordMatch(spec.documentationContext, window)
  ) {
    return true;
  }
  return false;
}

export function detect(text, options) {
  const effectiveOptions = normalizeDetectArguments(options);
  const recognizerOptions = resolveRecognizerOptions(effectiveOptions);
  if (typeof text !== 'string' || text.length === 0) return [];
  const selected = selectRecognizers(effectiveOptions);
  if (selected.length === 0) return [];
  const normalizedText = normalizeDigits(text);
  const hasAt = normalizedText.includes('@');
  let merged = { starts: [], ends: [] };
  const pass = { starts: [], ends: [] };
  const found = [];
  for (const spec of selected) {
    if (!hasAt && spec.requiresAt) continue;
    // Resolve the recognizer's per-call configuration once, before any match
    // is inspected, so every hook of this call sees the same snapshot.
    const callOptions = spec.prepareCall
      ? spec.prepareCall(recognizerOptions ? recognizerOptions[spec.id] : undefined)
      : recognizerOptions
        ? recognizerOptions[spec.id]
        : undefined;
    pass.starts.length = 0;
    pass.ends.length = 0;
    const re = new RegExp(spec.regex.source, spec.regex.flags.includes('g')
      ? spec.regex.flags
      : `${spec.regex.flags}g`);
    re.lastIndex = 0;
    let match;
    while ((match = re.exec(normalizedText)) !== null) {
      let start = match.index;
      let raw = match[0];
      if (raw.length === 0) { re.lastIndex += 1; continue; }
      let end = start + raw.length;
      if (spec.narrow) {
        // The recognizer may narrow the regex match to the identifier
        // actually inside it (or reject it); the narrowed span participates
        // in claiming, validation and the reported result.
        const narrowed = spec.narrow(
          raw,
          { start, end, text: normalizedText },
          callOptions,
        );
        if (!narrowed) continue;
        [start, end] = validatedNarrowedSpan(narrowed, start, end, spec.id);
        raw = normalizedText.slice(start, end);
      }
      if (overlaps(merged.starts, merged.ends, start, end) ||
          overlaps(pass.starts, pass.ends, start, end)) continue;
      if (spec.validator && !spec.validator(raw, callOptions)) continue;
      const windowStart = Math.max(0, start - CONTEXT_WINDOW);
      const windowEnd = Math.min(normalizedText.length, end + CONTEXT_WINDOW);
      const window = normalizedText.slice(windowStart, windowEnd);
      const matchContext = { start, end, windowStart, windowEnd, text: raw };
      if (spec.contextRequired && !hasKeywordMatch(spec.contextKeywords, window)) continue;
      const preceding = normalizedText.slice(Math.max(0, start - NEGATIVE_CONTEXT_LOOKBEHIND), start);
      if (isDisqualified(spec, raw, window, preceding, matchContext, callOptions)) continue;
      pass.starts.push(start);
      pass.ends.push(end);
      const strength = spec.strengthFn
        ? spec.strengthFn(raw, window, matchContext, callOptions)
        : defaultStrength(spec, window);
      const canonicalValue = spec.canonicalizer ? spec.canonicalizer(raw, callOptions) : raw;
      const result = {
        class: spec.id,
        entity_type: spec.entityType,
        category: spec.category,
        region: spec.region,
        countries: Array.from(spec.countries),
        start,
        end,
        text: raw,
        strength,
        validated: Boolean(spec.checksumValidated || spec.reportsValidated),
        canonical: canonicalValue === null || canonicalValue === undefined
          ? null
          : String(canonicalValue),
        placeholder: spec.placeholder,
      };
      if (spec.resultExtras) Object.assign(result, spec.resultExtras(raw, callOptions));
      found.push(result);
    }
    if (pass.starts.length) {
      merged = mergeSpans(merged.starts, merged.ends, pass.starts, pass.ends);
    }
  }
  found.sort((a, b) => a.start - b.start || a.end - b.end);
  return found;
}

const OPTION_KEYS = new Set([
  'regions', 'countries', 'classes', 'includeGlobal', 'include_global',
  'recognizerOptions',
]);

function isPlainObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value) && !(value instanceof RegExp);
}

function looksLikeOptions(value) {
  return isPlainObject(value) && Object.keys(value).some((key) => OPTION_KEYS.has(key));
}

// Per-call recognizer configuration: `{ recognizerOptions: { dob: {...} } }`
// lets one detect() call configure a single recognizer without touching the
// module-wide configuration other callers see. Recognizer ids and aliases are
// both accepted as keys; values must be plain option objects.
function resolveRecognizerOptions(options) {
  const mapping = options.recognizerOptions;
  if (mapping === undefined || mapping === null) return null;
  if (typeof mapping !== 'object' || Array.isArray(mapping)) {
    throw new TypeError('recognizerOptions: must be an object of recognizer options');
  }
  const all = allRecognizers();
  const aliases = new Map();
  for (const spec of all) {
    for (const alias of spec.aliases) aliases.set(alias, spec.id);
  }
  const resolved = {};
  for (const key of Object.keys(mapping)) {
    const value = mapping[key];
    if (value === null || typeof value !== 'object' || Array.isArray(value)) {
      throw new TypeError(`recognizerOptions.${key}: must be an object`);
    }
    const id = aliases.get(key) || key;
    if (!all.some((spec) => spec.id === id)) {
      throw new Error(`unknown recognizer for recognizerOptions: ${key}`);
    }
    resolved[id] = value;
  }
  return resolved;
}

export function normalizeDetectArguments(second) {
  if (second === undefined || second === null) return {};
  if (!isPlainObject(second)) {
    throw new TypeError(
      'options must be an object of option names, not a class filter'
    );
  }
  const unknown = Object.keys(second).filter((key) => !OPTION_KEYS.has(key));
  if (unknown.length) throw new Error(`unknown option(s): ${unknown.join(', ')}`);
  return second;
}

export function countMatches(text, options = {}) {
  const found = detect(text, options);
  const counts = {};
  const strongCounts = {};
  for (const item of found) {
    counts[item.class] = (counts[item.class] || 0) + 1;
    if (item.strength === 'strong') {
      strongCounts[item.class] = (strongCounts[item.class] || 0) + 1;
    }
  }
  const strongTotal = Object.values(strongCounts).reduce((a, b) => a + b, 0);
  // Shared snake_case contract, identical to the Python implementation.
  return {
    counts,
    total: found.length,
    strong_counts: strongCounts,
    strong_total: strongTotal,
  };
}

export function redact(text, placeholder, options) {
  if (!text) return text;
  let effectivePlaceholder = placeholder;
  let effectiveOptions = options === undefined ? {} : options;
  if (placeholder !== null && typeof placeholder === 'object' && !Array.isArray(placeholder) && looksLikeOptions(placeholder)) {
    if (options !== undefined) throw new Error('options provided twice to redact');
    effectiveOptions = placeholder;
    effectivePlaceholder = undefined;
  }
  const found = detect(text, effectiveOptions);
  let out = '';
  let last = 0;
  for (const item of found) {
    out += text.slice(last, item.start);
    if (effectivePlaceholder && typeof effectivePlaceholder === 'object') {
      out += Object.prototype.hasOwnProperty.call(effectivePlaceholder, item.class)
        ? effectivePlaceholder[item.class]
        : '<masked>';
    } else if (effectivePlaceholder) {
      out += effectivePlaceholder;
    } else {
      out += item.placeholder;
    }
    last = item.end;
  }
  return out + text.slice(last);
}

export function getRecognizers(options = {}) {
  const effectiveOptions = normalizeDetectArguments(options);
  return selectRecognizers(effectiveOptions).map((spec) => specMetadata(spec));
}

export function getRecognizer(id) {
  const meta = getRecognizers().find((item) => item.id === id || item.aliases.includes(id));
  if (!meta) throw new Error(`unknown identifier class: ${id}`);
  return meta;
}

export function canonicalize(classId, raw) {
  const all = allRecognizers();
  const spec = all.find((item) => item.id === classId)
    || all.find((item) => item.aliases.includes(classId));
  if (!spec) throw new Error(`unknown identifier class: ${classId}`);
  const value = spec.canonicalizer ? spec.canonicalizer(raw) : raw;
  return value === null || value === undefined ? null : String(value);
}
