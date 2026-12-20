import unittest

from indian_pii import count_matches, detect, redact


def classes(text):
    return [i.data_class for i in detect(text)]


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
        self.assertEqual(classes("card 4111 1111 1111 1111"), ["creditcard"])

    def test_failed_check_digit_falls_through(self):
        # 12 digits: not a card shape -> bank account
        self.assertEqual(classes("acct 1234 5678 9012"), ["bank"])

    def test_aadhaar_requires_verhoeff(self):
        self.assertEqual(classes("aadhaar 2345 6789 0124"), ["aadhaar"])
        self.assertNotIn("aadhaar", classes("aadhaar 2345 6789 0125"))


class OutputTest(unittest.TestCase):
    def test_spans(self):
        text = "PAN ABCDE1234F, phone +91 98765 43210"
        found = detect(text)
        self.assertEqual([text[i.start:i.end] for i in found], ["ABCDE1234F", "+91 98765 43210"])

    def test_redact(self):
        self.assertEqual(redact("PAN ABCDE1234F"), "PAN <PAN>")
        self.assertEqual(redact("nothing here"), "nothing here")

    def test_count_matches(self):
        result = count_matches("PAN ABCDE1234F and GSTIN 27AAACR5055K1Z7")
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["counts"], {"gstin": 1, "pan": 1})

    def test_restrict_classes(self):
        text = "PAN ABCDE1234F and GSTIN 27AAACR5055K1Z7"
        self.assertEqual([i.data_class for i in detect(text, classes=["pan"])], ["pan"])


if __name__ == "__main__":
    unittest.main()

class LongRunTest(unittest.TestCase):
    def test_grouped_long_run_is_fully_redacted(self):
        # a 20-digit grouped run used to leave a leading group in the clear
        self.assertEqual(redact("acct 1234 5678 9012 3456 7890"), "acct <BANK_ACCOUNT>")

    def test_unknown_class_fails_loudly(self):
        with self.assertRaises(ValueError):
            detect("PAN ABCDE1234F", classes=["typo"])

    def test_large_at_free_paste_scans_quickly(self):
        # quadratic backtracking before the @-gate (100k chars took ~20 s)
        import time

        text = "a" * 100000
        start = time.monotonic()
        self.assertEqual(detect(text), [])
        self.assertLess(time.monotonic() - start, 2.0)

    def test_lowercase_ifsc(self):
        self.assertEqual(classes("ifsc hdfc0001234"), ["ifsc"])

    def test_devanagari_digits(self):
        self.assertEqual(classes("aadhaar २३४५ ६७८९ ०१२४"), ["aadhaar"])
        self.assertEqual(detect("aadhaar २३४५ ६७८९ ०१२४")[0].start, 8)

    def test_normalize_digits(self):
        from indian_pii.detect import normalize_digits

        self.assertEqual(normalize_digits("२३४५"), "2345")
        self.assertEqual(normalize_digits("４１１１"), "4111")
        self.assertEqual(normalize_digits("abc १२३"), "abc 123")
        self.assertEqual(len(normalize_digits("a१b")), 3)
