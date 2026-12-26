// Helpers for digit-run recognizers.
//
// Several number patterns (payment cards, Aadhaar, mobiles, ...) match a
// whole run of digits separated by single spaces or hyphens, while the
// identifier itself is a shorter prefix of that run: a trailing glued
// number (expiry `12/27`, CVV `123`, issue year `2027`) used to be absorbed
// by the greedy match and fail validation, with no retry — the identifier
// was reported as missed.
//
// The recognizer regex now consumes the whole run (run-maximal, guarded by
// `(?![ -]?[0-9])`), and its `narrow` hook re-finds the identifier inside
// the run with these helpers: candidate spans start at the run start and
// end at a group boundary (immediately before a separator, or at the run
// end), so the separator structure of the text disambiguates the split.

/**
 * Boundary offsets of a matched run: 0, the index of every separator
 * character, and the run length. A candidate span may end at any of these
 * (exclusive), i.e. immediately before a separator or at the run end.
 */
export function runBoundaries(run) {
  const bounds = [0];
  for (let i = 0; i < run.length; i += 1) {
    if (/[\s-]/.test(run[i])) bounds.push(i);
  }
  bounds.push(run.length);
  return bounds;
}

/**
 * Candidate sub-spans `[relativeStart, relativeEnd]` of a matched run that
 * start at `from` and end at a group boundary, holding between `minLength`
 * and `maxLength` digits, ordered by the caller's preference:
 * `longestFirst` prefers longer candidates (classes whose longer form
 * subsumes a shorter valid prefix, e.g. the 16-digit ABHA form over its
 * 14-digit prefix); the default prefers the shortest (a trailing glued
 * number must never extend the match past the identifier).
 */
export function candidateSpans(run, from, minLength, maxLength, longestFirst = false) {
  const bounds = runBoundaries(run);
  // Prefix digit counts at every character position, computed once, so the
  // candidate scan stays linear in the run length even for giant runs.
  const digitsAt = new Uint32Array(run.length + 1);
  for (let i = 0; i < run.length; i += 1) {
    digitsAt[i + 1] = digitsAt[i] + (run[i] >= '0' && run[i] <= '9' ? 1 : 0);
  }
  const spans = [];
  for (const end of bounds) {
    if (end <= from) continue;
    const count = digitsAt[end] - digitsAt[from];
    if (count >= minLength && count <= maxLength) {
      spans.push([from, end, count]);
    }
  }
  spans.sort((a, b) =>
    longestFirst
      ? b[2] - a[2] || a[0] - b[0] || a[1] - b[1]
      : a[2] - b[2] || a[0] - b[0] || a[1] - b[1]
  );
  return spans;
}
