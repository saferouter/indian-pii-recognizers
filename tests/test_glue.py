"""Trailing glued numbers (expiry dates, CVVs, issue years, references) used
to be absorbed by greedy digit-run matches and fail validation with no
retry, hiding the identifier — or (for UPI/ABHA addresses) matched the front
of an email hostname. Mirrors js/glue.test.mjs."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402


class GluedNumberTest(unittest.TestCase):
    def test_trailing_glued_number_does_not_hide_a_payment_card(self):
        for text, match, redacted in (
            ("card 4111 1111 1111 1111 12/27", "4111 1111 1111 1111", "card <CREDIT_CARD> 12/27"),
            ("card 4111111111111111 123", "4111111111111111", "card <CREDIT_CARD> 123"),
            ("card 4111 1111 1111 1111 2027", "4111 1111 1111 1111", "card <CREDIT_CARD> 2027"),
            ("card 4111 1111 1111 1111 123", "4111 1111 1111 1111", "card <CREDIT_CARD> 123"),
        ):
            with self.subTest(text=text):
                found = sp.detect(text)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["class"], "credit_card")
                self.assertEqual(found[0]["text"], match)
                self.assertEqual(found[0]["canonical"], "4111111111111111")
                self.assertEqual(sp.redact(text), redacted)

    def test_ungrouped_glued_run_is_not_a_card(self):
        # Without separator boundaries the card prefix cannot be
        # distinguished from the glued digits; no card is reported (a weak
        # bank candidate may claim the run, as before the fix).
        found = sp.detect("card 41111111111111112027")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["class"], "bank")
        self.assertEqual(found[0]["strength"], "weak")

    def test_trailing_glued_number_does_not_hide_an_aadhaar_number(self):
        for text, match, redacted in (
            ("Aadhaar 2345 6789 0124 2026", "2345 6789 0124", "Aadhaar <AADHAAR> 2026"),
            ("Aadhaar 2345-6789-0124 2026", "2345-6789-0124", "Aadhaar <AADHAAR> 2026"),
        ):
            with self.subTest(text=text):
                found = sp.detect(text)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["class"], "aadhaar")
                self.assertEqual(found[0]["text"], match)
                self.assertEqual(sp.redact(text), redacted)
        # An invalid Aadhaar stays rejected even with glue around it (the
        # coincidental Luhn-valid card claim over the whole run predates
        # this fix and is unchanged).
        self.assertFalse(
            any(m["class"] == "aadhaar" for m in sp.detect("Aadhaar 2345 6789 0125 2026"))
        )

    def test_trailing_glued_numbers_do_not_hide_mobile_numbers(self):
        for text, expected in (
            ("call 9876543210 123", ("mobile", "9876543210")),
            ("call 98765 43210 123", ("mobile", "98765 43210")),
            ("call +91 98765 43210 123", ("mobile91", "+91 98765 43210")),
        ):
            with self.subTest(text=text):
                found = sp.detect(text)
                self.assertEqual(len(found), 1)
                self.assertEqual((found[0]["class"], found[0]["text"]), expected)

    def test_trailing_glued_numbers_do_not_hide_an_abha_number(self):
        glued = sp.detect("ABHA 12-3456-7890-1234 5678")
        self.assertEqual(len(glued), 1)
        self.assertEqual(glued[0]["class"], "abha")
        self.assertEqual(glued[0]["text"], "12-3456-7890-1234")
        # The legacy 16-digit form wins over its valid 14-digit prefix.
        legacy = sp.detect("ABHA 12-3456-7890-1234-56 78")
        self.assertEqual(len(legacy), 1)
        self.assertEqual(legacy[0]["text"], "12-3456-7890-1234-56")

    def test_trailing_glued_numbers_do_not_hide_a_singapore_phone(self):
        found = sp.detect("call 8123 4567 1234")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["class"], "sg_phone")
        self.assertEqual(found[0]["text"], "8123 4567")

    def test_a_following_word_does_not_hide_an_iban(self):
        for text, match in (
            ("BE68539007547034 from John", "BE68539007547034"),
            ("BE68 5390 0754 7034 then pay", "BE68 5390 0754 7034"),
            ("IBAN DE89 3704 0044 0532 0130 00 paid", "DE89 3704 0044 0532 0130 00"),
            ("GB82 WEST 1234 5698 7654 32 paid", "GB82 WEST 1234 5698 7654 32"),
        ):
            with self.subTest(text=text):
                found = sp.detect(text)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["class"], "iban")
                self.assertEqual(found[0]["text"], match)
        # Lowercase input keeps matching, and a wrong country length is not
        # reported even when a longer shape would fit.
        self.assertEqual(sp.detect("be68539007547034")[0]["canonical"], "BE68539007547034")
        self.assertEqual(sp.detect("DE68539007547034 from John"), [])

    def test_upi_handle_is_not_reported_for_an_email_hostname(self):
        self.assertEqual(sp.detect("pay john@gmail.com", classes=["upi"]), [])
        self.assertEqual(
            sp.redact("pay john@gmail.com", classes=["upi"]),
            "pay john@gmail.com",
        )
        self.assertEqual(sp.detect("pay john@gmail.com")[0]["class"], "email")
        # A real UPI handle without a hostname suffix still matches.
        found = sp.detect("pay priya@okhdfcbank", classes=["upi"])
        self.assertEqual([m["text"] for m in found], ["priya@okhdfcbank"])
        # An ABHA address is not reported inside a dotted hostname either.
        self.assertEqual(sp.detect("mail x@abdm.com", classes=["abha_address"]), [])

    def test_first_number_of_a_glued_run_wins_and_the_rest_stays_detected(self):
        # A separator-glued pair of phones: the old guard missed the first
        # one entirely. Both numbers are still detected; the second was and
        # remains a US-phone-shape claim under the global scope.
        found = sp.detect("call 9876543210 9876543210")
        self.assertEqual([m["text"] for m in found], ["9876543210", "9876543210"])


if __name__ == "__main__":
    unittest.main()
