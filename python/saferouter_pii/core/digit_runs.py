"""Helpers for digit-run recognizers.

Several number patterns (payment cards, Aadhaar, mobiles, ...) match a
whole run of digits separated by single spaces or hyphens, while the
identifier itself is a shorter prefix of that run: a trailing glued number
(expiry ``12/27``, CVV ``123``, issue year ``2027``) used to be absorbed by
the greedy match and fail validation, with no retry — the identifier was
reported as missed.

The recognizer regex now consumes the whole run (run-maximal, guarded by
``(?![ -]?[0-9])``), and its ``narrow_fn`` hook re-finds the identifier
inside the run with these helpers: candidate spans start at the run start
and end at a group boundary (immediately before a separator, or at the run
end), so the separator structure of the text disambiguates the split.
"""

import re

_SEPARATOR = re.compile(r"[\s-]")


def run_boundaries(run):
    """Boundary offsets of a matched run.

    0, the index of every separator character and the run length. A
    candidate span may end at any of these (exclusive), i.e. immediately
    before a separator or at the run end.
    """
    bounds = [0]
    for index, char in enumerate(run):
        if _SEPARATOR.match(char):
            bounds.append(index)
    bounds.append(len(run))
    return bounds


def candidate_spans(run, start, min_length, max_length, longest_first=False):
    """Candidate sub-spans ``[relativeStart, relativeEnd]`` of a matched run.

    Candidates start at ``start`` and end at a group boundary, holding
    between ``min_length`` and ``max_length`` digits, ordered by the
    caller's preference: ``longest_first`` prefers longer candidates
    (classes whose longer form subsumes a shorter valid prefix, e.g. the
    16-digit ABHA form over its 14-digit prefix); the default prefers the
    shortest (a trailing glued number must never extend the match past the
    identifier).

    Prefix digit counts are computed once so the scan stays linear in the
    run length even for giant runs.
    """
    digits_at = [0] * (len(run) + 1)
    for index, char in enumerate(run):
        digits_at[index + 1] = digits_at[index] + (1 if "0" <= char <= "9" else 0)
    spans = []
    for end in run_boundaries(run):
        if end <= start:
            continue
        count = digits_at[end] - digits_at[start]
        if min_length <= count <= max_length:
            spans.append([start, end, count])
    spans.sort(
        key=lambda span: (-span[2], span[0], span[1])
        if longest_first
        else (span[2], span[0], span[1])
    )
    return spans
