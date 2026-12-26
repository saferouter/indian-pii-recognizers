"""Detection semantics for the canonical Python API: priority, strength,
counting, redaction, performance guards and digit normalisation."""

import pathlib
import sys
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402


def classes(text, options=None):
    found = sp.detect(text, options) if options is not None else sp.detect(text)
    return [i["class"] for i in found]


class PriorityTest(unittest.TestCase):
    def test_gstin_claims_before_pan(self):
        # a GSTIN embeds a PAN-shaped substring; it must be one match
        self.assertEqual(classes("GSTIN 27AAACR5055K1Z7"), ["gstin"])

    def test_email_claims_before_upi(self):
        self.assertEqual(classes("write to rajesh@example.com"), ["email"])
        self.assertEqual(classes("pay rajesh@okhdfcbank"), ["upi"])

    def test_prefixed_mobile_claims_before_bare(self):
        self.assertEqual(classes("call +91 98765 43210"), ["mobile91"])

    def test_card_claims_before_bank(self):
        self.assertEqual(classes("card 4111 1111 1111 1111"), ["credit_card"])

    def test_failed_check_digit_falls_through(self):
        # 12 digits: not a card shape -> bank account
        self.assertEqual(classes("acct 1234 5678 9012"), ["bank"])

    def test_aadhaar_requires_verhoeff(self):
        self.assertEqual(classes("aadhaar 2345 6789 0124"), ["aadhaar"])
        self.assertNotIn("aadhaar", classes("aadhaar 2345 6789 0125"))


class OutputTest(unittest.TestCase):
    def test_spans(self):
        text = "PAN ABCDE1234F, phone +91 98765 43210"
        found = sp.detect(text)
        self.assertEqual(
            [text[i["start"]:i["end"]] for i in found],
            ["ABCDE1234F", "+91 98765 43210"],
        )

    def test_redact(self):
        self.assertEqual(sp.redact("PAN ABCDE1234F"), "PAN <PAN>")
        self.assertEqual(sp.redact("nothing here"), "nothing here")

    def test_count_matches(self):
        result = sp.count_matches("PAN ABCDE1234F and GSTIN 27AAACR5055K1Z7")
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["counts"], {"gstin": 1, "pan": 1})

    def test_restrict_classes(self):
        text = "PAN ABCDE1234F and GSTIN 27AAACR5055K1Z7"
        self.assertEqual([i["class"] for i in sp.detect(text, classes=["pan"])], ["pan"])


class StrengthTest(unittest.TestCase):
    def test_shape_only_classes_are_weak_without_context(self):
        self.assertEqual([i["strength"] for i in sp.detect("123456789012")], ["weak"])
        self.assertEqual([i["strength"] for i in sp.detect("9876543210")], ["weak"])
        self.assertEqual([i["strength"] for i in sp.detect("12-3456-7890-1234-56")], ["weak"])

    def test_keywords_upgrade_shape_only_classes(self):
        self.assertEqual([i["strength"] for i in sp.detect("account 123456789012")], ["strong"])
        self.assertEqual([i["strength"] for i in sp.detect("call 9876543210")], ["strong"])
        self.assertEqual([i["strength"] for i in sp.detect("ABHA 12-3456-7890-1234-56")], ["strong"])

    def test_keyword_window_is_bounded(self):
        near = "account " + "x" * 30 + " 123456789012"
        far = "account " + "x" * 45 + " 123456789012"
        self.assertEqual([i["strength"] for i in sp.detect(near)], ["strong"])
        self.assertEqual([i["strength"] for i in sp.detect(far)], ["weak"])

    def test_pan_holder_character(self):
        self.assertEqual([i["strength"] for i in sp.detect("ABCPD1234F")], ["strong"])  # P = individual
        self.assertEqual([i["strength"] for i in sp.detect("ABCDE1234F")], ["weak"])  # D is not a holder type
        self.assertEqual([i["strength"] for i in sp.detect("PAN ABCDE1234F")], ["strong"])  # keyword

    def test_pan_keyword_does_not_match_inside_words(self):
        self.assertEqual([i["strength"] for i in sp.detect("JAPAN ABCDE1234F")], ["weak"])

    def test_other_classes_are_always_strong(self):
        cases = [
            ("aadhaar 2345 6789 0124", "aadhaar"),
            ("card 4111 1111 1111 1111", "credit_card"),
            ("GSTIN 27AAACR5055K1Z7", "gstin"),
            ("pay rajesh@okhdfcbank", "upi"),
            ("+91 98765 43210", "mobile91"),
        ]
        for text, _ in cases:
            self.assertEqual([i["strength"] for i in sp.detect(text)], ["strong"], text)

    def test_ifsc_uppercase_is_strong_without_context(self):
        self.assertEqual([i["strength"] for i in sp.detect("HDFC0001234")], ["strong"])

    def test_ifsc_lowercase_needs_context(self):
        # The case-insensitive shape also fits junk like ``item0000001``;
        # a lowercase code is only strong when bank context vouches for it.
        self.assertEqual([i["strength"] for i in sp.detect("item0000001")], ["weak"])
        self.assertEqual([i["strength"] for i in sp.detect("neft hdfc0001234")], ["strong"])

    def test_count_matches_reports_strong(self):
        # 1-leading numbers cannot be aadhaar ([2-9] lead) or mobile ([6-9]);
        # the gap keeps the first outside the second's keyword window
        text = "111111111111 " + "x" * 60 + " account 122222222222"
        result = sp.count_matches(text)
        self.assertEqual(result["counts"], {"bank": 2})
        self.assertEqual(result["strong_counts"], {"bank": 1})
        self.assertEqual(result["strong_total"], 1)
        self.assertEqual(result["total"], 2)


class PerfRegressionTest(unittest.TestCase):
    def test_one_at_in_a_long_run_is_not_quadratic(self):
        # The email rule used to rescan the whole remaining run from every
        # start position whenever the '@' could not complete a match: a
        # 200k-character paste took ~80s. The bounded local part and the
        # run-start lookbehind keep the scan linear.
        text = "a" * 200_000 + "@" + "a" * 100_000 + " end rajesh@example.com"
        start = time.monotonic()
        found = sp.count_matches(text)
        elapsed = time.monotonic() - start
        self.assertEqual(found["counts"].get("email"), 1)
        self.assertLess(elapsed, 10.0, f"scan took {elapsed:.2f}s — quadratic behaviour is back")

    def test_long_local_part_is_still_detected(self):
        # RFC 5321 caps the local part at 64 characters; the scan bounds its
        # match the same way. A longer run still yields the class — only the
        # reported span shrinks to the last 64 characters of it.
        self.assertEqual([i["class"] for i in sp.detect("x" * 100 + "@example.com")], ["email"])

    def test_match_dense_text_is_not_quadratic(self):
        # Span claiming used to rescan every accepted span per candidate: a
        # 1.1MB CSV of phone numbers took tens of seconds in the JS engine.
        # The interval index keeps claiming near-linear in the matches.
        text = "9876543210\n" * 100_000
        start = time.monotonic()
        found = sp.count_matches(text)
        elapsed = time.monotonic() - start
        self.assertEqual(found["total"], 100_000)
        self.assertLess(elapsed, 10.0, f"scan took {elapsed:.2f}s — quadratic claiming is back")

    def test_cross_class_claiming_still_applies(self):
        # mobile claims the 10-digit runs first; bank may only take the
        # 12-digit number the mobile shape cannot cover
        result = sp.count_matches("Savings 9876543210 neft 9876543210 rtgs 123456789012")
        self.assertEqual(result["counts"], {"mobile": 2, "bank": 1})


class LongRunTest(unittest.TestCase):
    def test_grouped_long_run_is_fully_redacted(self):
        # a 20-digit grouped run used to leave a leading group in the clear
        self.assertEqual(sp.redact("acct 1234 5678 9012 3456 7890"), "acct <BANK_ACCOUNT>")

    def test_unknown_class_fails_loudly(self):
        with self.assertRaises(ValueError):
            sp.detect("PAN ABCDE1234F", classes=["typo"])

    def test_generator_classes_are_not_exhausted_silently(self):
        # `classes` is iterated once now; a generator used to be consumed
        # by the unknown-class check and left `wanted` empty — the call
        # detected nothing, without any error.
        gen = (c for c in ["pan"])
        self.assertEqual([i["class"] for i in sp.detect("PAN ABCDE1234F", classes=gen)], ["pan"])
        # An explicitly empty selection selects nothing (not everything).
        self.assertEqual(sp.detect("PAN ABCDE1234F", classes=iter(())), [])
        # A non-iterable is a TypeError, not a silent no-match.
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", classes=42)

    def test_legacy_positional_class_filter_is_removed(self):
        # Only the options mapping is accepted as the second argument.
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", "pan")
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", ["pan"])

    def test_large_at_free_paste_scans_quickly(self):
        # quadratic backtracking before the @-gate (100k chars took ~20 s)
        text = "a" * 100000
        start = time.monotonic()
        self.assertEqual(sp.detect(text), [])
        self.assertLess(time.monotonic() - start, 5.0)

    def test_lowercase_ifsc(self):
        self.assertEqual(classes("ifsc hdfc0001234"), ["ifsc"])

    def test_devanagari_digits(self):
        self.assertEqual(classes("aadhaar २३४५ ६७८९ ०१२४"), ["aadhaar"])
        self.assertEqual(sp.detect("aadhaar २३४५ ६७८९ ०१२४")[0]["start"], 8)

    def test_normalize_digits(self):
        self.assertEqual(sp.normalize_digits("२३४५"), "2345")
        self.assertEqual(sp.normalize_digits("４１１１"), "4111")
        self.assertEqual(sp.normalize_digits("abc १२३"), "abc 123")
        self.assertEqual(len(sp.normalize_digits("a१b")), 3)


if __name__ == "__main__":
    unittest.main()
