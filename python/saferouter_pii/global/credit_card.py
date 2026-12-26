import re

from ..core.digit_runs import candidate_spans
from ..core.normalization import ascii_digits
from ..registry import RecognizerSpec, register_recognizer

# The regex consumes the whole digit run (13+ digits, separators allowed
# between digits, run-maximal, no upper length limit — the single greedy
# repetition scans linearly, like the bank pattern) instead of stopping
# before a following number: ``4111 1111 1111 1111 12/27`` used to either
# absorb the expiry into an 18-digit match (Luhn fails) or miss the card
# outright, and a finite bound would re-hide the card whenever a longer
# digit sequence follows. The ``narrow_fn`` hook re-finds the card inside
# the run: the shortest card-length prefix that ends at a group boundary
# and passes Luhn wins.
_CARD_MIN_DIGITS = 13
_CARD_MAX_DIGITS = 19

_CREDIT_CARD = re.compile(
    r"(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){12,}"
    r"(?![ -]?[0-9])(?![A-Za-z0-9])"
)


def luhn_valid(value):
    digits = ascii_digits(value)
    if not digits:
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _narrow_card(raw, match, options=None):
    for start, end, _count in candidate_spans(
        raw, 0, _CARD_MIN_DIGITS, _CARD_MAX_DIGITS
    ):
        text = match["text"][match["start"] + start : match["start"] + end]
        if luhn_valid(text):
            return {"start": match["start"] + start, "end": match["start"] + end}
    return None


register_recognizer(
    RecognizerSpec(
        id="credit_card",
        entity_type="CREDIT_CARD",
        category="financial",
        region="GLOBAL",
        countries=(),
        sensitivity="high",
        description="Payment card number (Luhn checked)",
        regex=_CREDIT_CARD,
        placeholder="<CREDIT_CARD>",
        priority=20,
        checksum_validated=True,
        aliases=("creditcard",),
        validator=luhn_valid,
        canonicalizer=ascii_digits,
        narrow_fn=_narrow_card,
    )
)
