import unittest

from indian_pii import canonicalize, detect, validators


class SharedContractTest(unittest.TestCase):
    """Regression coverage for the Python/JavaScript contract in docs/PARITY.md."""

    def test_non_ascii_digits_outside_normalisation_map_fail_cleanly(self):
        self.assertEqual(detect("27AAACR๕๐๕๕K1Z7", "gstin"), [])
        self.assertEqual(detect("๒๗AAACR5055K1Z7", "gstin"), [])
        self.assertFalse(validators.pan_valid("ABCDE๑๒๓๔F"))
        self.assertFalse(validators.gstin_valid("๒๗AAACR5055K1Z7"))
        self.assertFalse(validators.gstin_valid("27AAACR5055K1Z7\n"))

    def test_ascii_boundaries_and_folding_match_js(self):
        self.assertTrue(validators.address_valid("12 MG Roadé"))
        self.assertTrue(validators.address_valid("12 MG Roadß"))
        self.assertFalse(validators.name_valid("Rahul\x1cSharma"))
        found = detect("-FPXcY@CC", "upi")
        self.assertEqual(
            [(i.data_class, i.text, i.start) for i in found],
            [("upi", "FPXcY@CC", 1)],
        )

    def test_shared_whitespace_contract(self):
        # FEFF is whitespace in the shared contract; U+001C-1F and U+0085 are not.
        self.assertEqual(canonicalize("dob", "\ufeff15 August 1990\ufeff"), "15 August 1990")
        self.assertEqual(
            canonicalize("name", "\x1c Rahul\x1f Sharma \ufeff"),
            "\x1c rahul\x1f sharma",
        )
        self.assertTrue(validators.name_valid("\ufeffRahul Sharma\ufeff"))
        self.assertFalse(validators.name_valid("Rahul\u001cSharma"))
        self.assertFalse(validators.name_valid("Rahul\u0085Sharma"))

    def test_bare_class_name_and_bad_classes(self):
        self.assertEqual(
            [i.data_class for i in detect("PAN ABCDE1234F", "pan")],
            ["pan"],
        )
        with self.assertRaises(TypeError):
            detect("PAN ABCDE1234F", 42)
        with self.assertRaises(ValueError):
            detect("PAN ABCDE1234F", "bogus")
        with self.assertRaises(ValueError):
            detect("PAN ABCDE1234F", ["pan", "bogus"])


if __name__ == "__main__":
    unittest.main()
