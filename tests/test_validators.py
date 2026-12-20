import unittest

from indian_pii.validators import (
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


if __name__ == "__main__":
    unittest.main()
