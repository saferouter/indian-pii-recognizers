"""Regression coverage for the Python/JavaScript contract in docs/PARITY.md."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402
from saferouter_pii.regions.india.validators import (  # noqa: E402
    address_valid,
    gstin_valid,
    name_valid,
    pan_valid,
)


class SharedContractTest(unittest.TestCase):
    def test_non_ascii_digits_outside_normalisation_map_fail_cleanly(self):
        self.assertEqual(sp.detect("27AAACR๕๐๕๕K1Z7", classes="gstin"), [])
        self.assertEqual(sp.detect("๒๗AAACR5055K1Z7", classes="gstin"), [])
        self.assertFalse(pan_valid("ABCDE๑๒๓๔F"))
        self.assertFalse(gstin_valid("๒๗AAACR5055K1Z7"))
        self.assertFalse(gstin_valid("27AAACR5055K1Z7\n"))

    def test_ascii_boundaries_and_folding_match_js(self):
        self.assertTrue(address_valid("12 MG Roadé"))
        self.assertTrue(address_valid("12 MG Roadß"))
        self.assertFalse(name_valid("Rahul\x1cSharma"))
        found = sp.detect("-FPXcY@CC", classes="upi")
        self.assertEqual(
            [(i["class"], i["text"], i["start"]) for i in found],
            [("upi", "FPXcY@CC", 1)],
        )

    def test_shared_whitespace_contract(self):
        # FEFF is whitespace in the shared contract; U+001C-1F and U+0085 are not.
        # DOB canonicalisation is ISO-8601 in the canonical implementation.
        self.assertEqual(sp.canonicalize("dob", "\ufeff15 August 1990\ufeff"), "1990-08-15")
        self.assertEqual(
            sp.canonicalize("name", "\x1c Rahul\x1f Sharma \ufeff"),
            "\x1c rahul\x1f sharma",
        )
        self.assertTrue(name_valid("\ufeffRahul Sharma\ufeff"))
        self.assertFalse(name_valid("Rahul\u001cSharma"))
        self.assertFalse(name_valid("Rahul\u0085Sharma"))

    def test_options_object_is_the_only_second_argument(self):
        # Only the options mapping (or keyword filters) is accepted.
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", "pan")
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", ["pan"])
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", 42)
        self.assertEqual(
            [i["class"] for i in sp.detect("PAN ABCDE1234F", classes="pan")],
            ["pan"],
        )

    def test_only_selected_classes_participate_in_overlap_resolution(self):
        expected_email = [("email", "alice@bank.co.in", 9, 25)]
        text = "write to alice@bank.co.in"
        self.assertEqual(
            [(i["class"], i["text"], i["start"], i["end"]) for i in sp.detect(text)],
            expected_email,
        )
        # With email deselected, the UPI handle must not match the front of
        # the email hostname (`alice@bank` inside `alice@bank.co.in` would
        # leave `.co.in` behind when redacting).
        self.assertEqual(sp.detect(text, classes=["upi"]), [])
        self.assertEqual(
            [
                (i["class"], i["text"], i["start"], i["end"])
                for i in sp.detect("pay priya@okhdfcbank", classes=["upi"])
            ],
            [("upi", "priya@okhdfcbank", 4, 20)],
        )
        self.assertEqual(
            [
                (i["class"], i["text"], i["start"], i["end"])
                for i in sp.detect("aadhaar 2345 6789 0124", classes=["bank"])
            ],
            [("bank", "2345 6789 0124", 8, 22)],
        )
        self.assertEqual(
            [
                (i["class"], i["text"], i["start"], i["end"])
                for i in sp.detect("card 4111 1111 1111 1111", classes=["bank"])
            ],
            [("bank", "4111 1111 1111 1111", 5, 24)],
        )


if __name__ == "__main__":
    unittest.main()
