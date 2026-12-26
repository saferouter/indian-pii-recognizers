"""Unit tests for the canonical India validator helpers."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402
from saferouter_pii.regions.india.validators import (  # noqa: E402
    gstin_check_char,
    gstin_valid,
    ifsc_valid,
    luhn_check_digit,
    luhn_valid,
    pan_valid,
    verhoeff_check_digit,
    verhoeff_valid,
)


class VerhoeffTest(unittest.TestCase):
    def test_check_digit_round_trip(self):
        for prefix in ("23456789012", "9876543210", "1", "765432109876"):
            number = prefix + verhoeff_check_digit(prefix)
            self.assertTrue(verhoeff_valid(number), number)

    def test_mutation_fails(self):
        prefix = "23456789012"
        number = prefix + verhoeff_check_digit(prefix)
        flipped = number[:-1] + str((int(number[-1]) + 1) % 10)
        self.assertFalse(verhoeff_valid(flipped))

    def test_non_digits_ignored(self):
        prefix = "23456789012"
        number = prefix + verhoeff_check_digit(prefix)
        grouped = "2345 6789 0124"
        self.assertEqual(number, "234567890124")
        self.assertTrue(verhoeff_valid(grouped))
        self.assertTrue(verhoeff_valid(number))

    def test_empty(self):
        self.assertFalse(verhoeff_valid(""))


class LuhnTest(unittest.TestCase):
    def test_known_vectors(self):
        self.assertTrue(luhn_valid("79927398713"))
        self.assertFalse(luhn_valid("79927398710"))
        self.assertTrue(luhn_valid("4111 1111 1111 1111"))

    def test_check_digit_round_trip(self):
        for prefix in ("411111111111111", "7992739871", "555555555555444"):
            self.assertTrue(luhn_valid(prefix + luhn_check_digit(prefix)))


class GstinTest(unittest.TestCase):
    def test_valid_vector(self):
        # Published example used across SafeRouter's guides.
        self.assertTrue(gstin_valid("27AAACR5055K1Z7"))

    def test_case_insensitive(self):
        self.assertTrue(gstin_valid("27aaacr5055k1z7"))

    def test_bad_check_character(self):
        self.assertFalse(gstin_valid("27AAACR5055K1Z8"))

    def test_bad_shape(self):
        self.assertFalse(gstin_valid("27AAACR5055K1Z"))
        self.assertFalse(gstin_valid("XXAAACR5055K1Z7"))

    def test_check_char(self):
        self.assertEqual(gstin_check_char("27AAACR5055K1Z"), "7")


class ShapeTest(unittest.TestCase):
    def test_pan(self):
        self.assertTrue(pan_valid("ABCDE1234F"))
        self.assertTrue(pan_valid("abcde1234f"))
        self.assertFalse(pan_valid("ABCD1234F"))
        self.assertFalse(pan_valid("ABCDE12345"))

    def test_ifsc(self):
        self.assertTrue(ifsc_valid("HDFC0001234"))
        self.assertFalse(ifsc_valid("HDFC1001234"))


class DigitPolicyTest(unittest.TestCase):
    """The strip behind the check digits is ASCII-only, like the JS side."""

    def test_superscripts_are_ignored_like_the_js_strip(self):
        # ² passes str.isdigit() but is not a digit to the JS /\D/g strip:
        # keeping it would let the Python validator see a different number
        # than the JS one for the same text. Both sides now IGNORE it
        # (like any separator), so neither can disagree.
        real = "23456789012" + verhoeff_check_digit("23456789012")
        self.assertTrue(verhoeff_valid(real))
        self.assertTrue(verhoeff_valid("²" + real), "a superscript is ignored, not a digit")
        self.assertTrue(verhoeff_valid(real + "²"))
        self.assertFalse(verhoeff_valid("²"), "a superscript alone is no number at all")

    def test_non_ascii_numerals_need_normalization_first(self):
        # Thai ๐ (U+0E50) is a decimal digit to str.isdigit() but not in
        # normalization's script ranges — and the JS /\D/g strip drops it.
        # The old isdigit() strip kept it, so Python alone could accept a
        # number the JS side sees as garbage. Now both drop it. Devanagari
        # numerals reach validators through normalize_digits (detect()
        # applies it before matching); normalizing first accepts, exactly
        # like normalizing before a JS call.
        thai = "๐๑๒๓๔๕๖๗๘๙"  # 0123456789 in Thai digits
        real = "234567890123" + verhoeff_check_digit("234567890123")
        deva = real.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
        self.assertFalse(verhoeff_valid(thai), "out-of-range numerals are dropped like the JS strip")
        self.assertFalse(verhoeff_valid(deva), "un-normalized numerals are dropped like the JS strip")
        self.assertEqual(sp.normalize_digits(deva), real)
        self.assertTrue(verhoeff_valid(sp.normalize_digits(deva)))


if __name__ == "__main__":
    unittest.main()
