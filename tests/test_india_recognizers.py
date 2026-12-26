"""Canonical India recognizers: validators, context gating, spans and claiming.

Ported from the legacy Phase 2 suites onto the unified recognizer API: the
`dob` class now lives in the global layer (see ``test_global_dob``), so the
cases here cover the 23 India-region recognizers.
"""

import pathlib
import sys
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402
from saferouter_pii.regions.india.validators import (  # noqa: E402
    abha_address_valid,
    abha_valid,
    address_valid,
    cin_valid,
    din_valid,
    driving_licence_valid,
    iec_valid,
    landline_valid,
    llpin_valid,
    name_valid,
    passport_valid,
    pincode_valid,
    tan_valid,
    utr_valid,
    voter_id_valid,
)

INDIA_CLASSES = sorted(
    item["id"]
    for item in sp.get_recognizers(regions=["IN"], include_global=False)
)
CHECKSUM_CLASSES = {"aadhaar", "credit_card", "gstin"}


def classes(text):
    return [item["class"] for item in sp.detect(text)]


class RegistryTest(unittest.TestCase):
    def test_registry_metadata_covers_every_india_class(self):
        live = {
            item["id"]: item
            for item in sp.get_recognizers(regions=["IN"], include_global=False)
        }
        self.assertEqual(set(live), set(INDIA_CLASSES))
        checksum = {"aadhaar", "credit_card", "gstin"}
        for class_id, meta in live.items():
            with self.subTest(class_id=class_id):
                spec = sp.recognizer_by_id(class_id)
                self.assertEqual(spec.id, class_id)
                self.assertEqual(spec.region, "IN")
                self.assertEqual(spec.countries, ("IN",))
                self.assertTrue(meta["placeholder"].startswith("<") and meta["placeholder"].endswith(">"))
                self.assertTrue(meta["entity_type"].startswith("IN_"))
                self.assertEqual(meta["entity_type"], spec.entity_type)
                self.assertEqual(meta["checksum_validated"], class_id in checksum)
                self.assertEqual(spec.checksum_validated, class_id in checksum)
                self.assertTrue(meta["category"])
                # mobile/mobile91/upi/bank are pure shape matches and have
                # no validator hook; every other India class validates.
                if class_id not in {"mobile", "mobile91", "upi", "bank"}:
                    self.assertIsNotNone(spec.validator)

    def test_structural_validators_are_not_checksum_classes(self):
        structural = {
            "passport", "voter_id", "driving_licence", "cin", "llpin", "tan",
            "din", "iec", "utr", "landline", "pincode", "abha",
            "abha_address", "name", "address",
        }
        self.assertTrue(structural <= set(INDIA_CLASSES))
        self.assertFalse(structural & CHECKSUM_CLASSES)


class StructuralValidatorTest(unittest.TestCase):
    def test_passport(self):
        self.assertTrue(passport_valid("A1234567"))
        self.assertTrue(passport_valid("a1234567"))
        self.assertFalse(passport_valid("A123456"))
        self.assertFalse(passport_valid("AB1234567"))

    def test_voter_id(self):
        self.assertTrue(voter_id_valid("ABC1234567"))
        self.assertTrue(voter_id_valid("abc1234567"))
        self.assertFalse(voter_id_valid("AB1234567"))
        self.assertFalse(voter_id_valid("ABC123456"))

    def test_driving_licence(self):
        self.assertTrue(driving_licence_valid("MH1420110012345"))
        self.assertTrue(driving_licence_valid("mh-14-2011-0012345"))
        self.assertFalse(driving_licence_valid("ZZ1420110012345"), "unknown state code")
        self.assertFalse(driving_licence_valid("MH1499010012345"), "implausible year")
        self.assertFalse(driving_licence_valid("MH142011001234"), "too short")

    def test_cin(self):
        self.assertTrue(cin_valid("U74999DL2015PTC123456"))
        self.assertTrue(cin_valid("L12345MH2020PLC000001"))
        self.assertFalse(cin_valid("U74999ZZ2015PTC123456"), "unknown state code")
        self.assertFalse(cin_valid("X74999DL2015PTC123456"), "must start L or U")
        self.assertFalse(cin_valid("U74999DL2015PTC12345"), "too short")

    def test_llpin(self):
        self.assertTrue(llpin_valid("AAB-1234"))
        self.assertTrue(llpin_valid("aab-1234"))
        self.assertFalse(llpin_valid("AA-1234"))
        self.assertFalse(llpin_valid("AAB1234"))
        self.assertFalse(llpin_valid("A1B-1234"))

    def test_tan(self):
        self.assertTrue(tan_valid("ABCD12345E"))
        self.assertTrue(tan_valid("abcd12345e"))
        self.assertFalse(tan_valid("ABCD1234E"))
        self.assertFalse(tan_valid("ABCDE1234F"))

    def test_din(self):
        self.assertTrue(din_valid("01234567"))
        self.assertFalse(din_valid("0123456"))
        self.assertFalse(din_valid("012345678"))

    def test_iec(self):
        self.assertTrue(iec_valid("0505001234"))
        self.assertTrue(iec_valid("ABCDE1234F"))
        self.assertFalse(iec_valid("123456789"))
        self.assertFalse(iec_valid("ABCDE12345"))

    def test_utr(self):
        self.assertTrue(utr_valid("20240301123456789012"))
        self.assertTrue(utr_valid("RATN00001234567890"))
        self.assertFalse(utr_valid("ABCDEFGHIJKL"), "must contain a digit")
        self.assertFalse(utr_valid("12345678901"), "too short")
        self.assertFalse(utr_valid("A" * 23 + "1"), "too long")

    def test_landline(self):
        self.assertTrue(landline_valid("022-12345678"))
        self.assertTrue(landline_valid("080 23456789"))
        self.assertTrue(landline_valid("+91 22 2345 6789"))
        self.assertTrue(landline_valid("91 22 2345 6789"))
        self.assertTrue(landline_valid("(022) 1234 5678"))
        self.assertFalse(landline_valid("022-1234567"), "only nine national digits")
        self.assertFalse(landline_valid("022-12345"))

    def test_pincode(self):
        self.assertTrue(pincode_valid("411001"))
        self.assertTrue(pincode_valid("110001"))
        self.assertTrue(pincode_valid("800001"))
        self.assertFalse(pincode_valid("011001"), "leading zero is not an Indian PIN")
        self.assertFalse(pincode_valid("911001"), "leading nine is not an Indian PIN")
        self.assertFalse(pincode_valid("41100"))

    def test_abha_number_and_address(self):
        self.assertTrue(abha_valid("12-3456-7890-1234"))
        self.assertTrue(abha_valid("12-3456-7890-1234-56"))
        self.assertFalse(abha_valid("12-3456-7890-123"))
        self.assertTrue(abha_address_valid("priya@abdm"))
        self.assertTrue(abha_address_valid("12345678901234@sbx"))
        self.assertTrue(abha_address_valid("legacy@ndhm"))
        self.assertFalse(abha_address_valid("priya@example.com"))

    def test_name_and_address_heuristics(self):
        self.assertTrue(name_valid("Rahul Sharma"))
        self.assertTrue(name_valid("Dr. Rajesh Kumar"))
        self.assertFalse(name_valid("Rahul"))
        self.assertTrue(address_valid("12 MG Road, Pune"))
        self.assertTrue(address_valid("Lotus Apartments, Pune"))
        self.assertFalse(address_valid("some ordinary sentence without a cue"))


class DetectionTest(unittest.TestCase):
    def test_contextual_positive_matches(self):
        cases = [
            ("Passport No: A1234567", "passport", "A1234567"),
            ("Voter ID: ABC1234567", "voter_id", "ABC1234567"),
            ("Driving Licence MH1420110012345", "driving_licence", "MH1420110012345"),
            ("Driving Licence MH-14-2011-0012345", "driving_licence", "MH-14-2011-0012345"),
            ("CIN U74999DL2015PTC123456", "cin", "U74999DL2015PTC123456"),
            ("LLPIN AAB-1234", "llpin", "AAB-1234"),
            ("TAN ABCD12345E", "tan", "ABCD12345E"),
            ("DIN 01234567", "din", "01234567"),
            ("IEC 0505001234", "iec", "0505001234"),
            ("IEC ABCDE1234F", "iec", "ABCDE1234F"),
            ("UTR 20240301123456789012", "utr", "20240301123456789012"),
            ("Landline 022-12345678", "landline", "022-12345678"),
            ("Landline +91 80 2345 6789", "landline", "+91 80 2345 6789"),
            ("PIN code 411001", "pincode", "411001"),
            ("ABHA 12-3456-7890-1234", "abha", "12-3456-7890-1234"),
            ("ABHA 12-3456-7890-1234-56", "abha", "12-3456-7890-1234-56"),
            ("ABHA address priya@abdm", "abha_address", "priya@abdm"),
            ("ABHA address 12345678901234@sbx", "abha_address", "12345678901234@sbx"),
            ("Name: Rahul Sharma", "name", "Rahul Sharma"),
            ("Name: Dr. Rajesh Kumar", "name", "Dr. Rajesh Kumar"),
            ("Address: 12 MG Road, Pune 411001", "address", "12 MG Road, Pune"),
            ("address: 12 mg road, pune 411001", "address", "12 mg road, pune"),
            ("Address: Flat 4B, Lotus Apartments, MG Road, Pune", "address", "Flat 4B, Lotus Apartments, MG Road, Pune"),
            ("Address: Sector 4, Gurugram 122001", "address", "Sector 4, Gurugram"),
            ("Address: House 22, Sector 15, Noida 201301", "address", "House 22, Sector 15, Noida"),
            ("Address: 1st Cross, Indiranagar, Bengaluru 560038", "address", "1st Cross, Indiranagar, Bengaluru"),
        ]
        for text, klass, match in cases:
            with self.subTest(text=text):
                found = sp.detect(text)
                matching = [i for i in found if i["class"] == klass]
                self.assertTrue(matching, f"{klass} not detected in {text!r}")
                self.assertEqual(matching[0]["text"], match)
                self.assertEqual(matching[0]["strength"], "strong")
                self.assertEqual(text[matching[0]["start"]:matching[0]["end"]], match)

    def test_dob_dates_are_detected_by_the_global_recognizer(self):
        cases = [
            ("DOB 15/08/1990", "15/08/1990"),
            ("date of birth: 1990-08-15", "1990-08-15"),
            ("janm tithi 15 August 1990", "15 August 1990"),
        ]
        for text, match in cases:
            with self.subTest(text=text):
                found = [i for i in sp.detect(text) if i["class"] == "dob"]
                self.assertTrue(found, text)
                self.assertEqual(found[0]["text"], match)
                self.assertEqual(found[0]["strength"], "strong")
                self.assertEqual(found[0]["entity_type"], "DATE_OF_BIRTH")

    def test_ambiguous_shapes_are_weak_without_context(self):
        cases = [
            ("A1234567", "passport"),
            ("ABC1234567", "voter_id"),
            ("MH1420110012345", "driving_licence"),
            ("U74999DL2015PTC123456", "cin"),
            ("ABCD12345E", "tan"),
            ("AAB-1234", "llpin"),
        ]
        for text, klass in cases:
            with self.subTest(text=text):
                found = sp.detect(text)
                self.assertEqual([i["class"] for i in found], [klass])
                self.assertEqual(found[0]["strength"], "weak")

    def test_context_required_classes_do_not_fire_bare(self):
        bare = [
            ("01234567", "din"),
            ("0505001234", "iec"),
            ("20240301123456789012", "utr"),
            ("022-12345678", "landline"),
            ("411001", "pincode"),
            ("15/08/1990", "dob"),
            ("Rahul Sharma", "name"),
            ("12 MG Road, Pune", "address"),
        ]
        for text, klass in bare:
            with self.subTest(text=text):
                self.assertNotIn(klass, classes(text))

    def test_documented_name_heuristic_limitation(self):
        # Names are a capitalised Latin or Indic-script heuristic; lowercase
        # Hinglish forms are still deferred to the optional NER layer rather
        # than guessed from arbitrary lowercase phrases.
        self.assertNotIn("name", classes("naam rahul sharma"))
        self.assertNotIn("name", classes("Name: rahul sharma"))

    def test_contextual_mobile_is_not_claimed_by_landline(self):
        self.assertEqual(
            [(i["class"], i["strength"]) for i in sp.detect("phone 98765 43210")],
            [("mobile", "strong")],
        )
        self.assertEqual(
            [(i["class"], i["strength"]) for i in sp.detect("phone +91 98765 43210")],
            [("mobile91", "strong")],
        )
        self.assertEqual(
            [(i["class"], i["strength"]) for i in sp.detect("phone 987-654-3210")],
            [("mobile", "strong")],
        )

    def test_arbitrary_numeric_strings_are_not_new_identifiers(self):
        for text in ("01234567", "411001", "15/08/1990", "1234567890"):
            with self.subTest(text=text):
                found = sp.detect(text)
                self.assertFalse(
                    {"din", "pincode", "dob", "iec"} & {i["class"] for i in found},
                    f"arbitrary number {text!r} became PII: {found}",
                )

    def test_invalid_formats_are_rejected(self):
        cases = [
            ("Driving Licence ZZ1420110012345", "driving_licence"),
            ("Driving Licence MH1499110012345", "driving_licence"),
            ("CIN U74999ZZ2015PTC123456", "cin"),
            ("LLPIN A1B-1234", "llpin"),
            ("TAN ABCD1234E", "tan"),
            ("DIN 0123456", "din"),
            ("IEC 123456789", "iec"),
            ("UTR abcdefghijkl", "utr"),
            ("Landline 022-1234567", "landline"),
            ("PIN code 911001", "pincode"),
            ("DOB 31/02/1990", "dob"),
            ("ABHA 12-3456-7890-123", "abha"),
            ("ABHA address priya@example", "abha_address"),
        ]
        for text, klass in cases:
            with self.subTest(text=text):
                self.assertNotIn(klass, classes(text))

    def test_invalid_licence_does_not_leak_into_bank(self):
        self.assertEqual(sp.detect("Driving Licence ZZ1420110012345"), [])

    def test_longer_numeric_runs_are_not_partially_claimed(self):
        self.assertNotIn("pincode", classes("PIN 411001 2345"))
        self.assertNotIn("din", classes("DIN 01234567 89"))

    def test_structural_classes_are_not_checksum_validated(self):
        cases = [
            ("Passport No: A1234567", "passport", "IN_PASSPORT"),
            ("Voter ID: ABC1234567", "voter_id", "IN_VOTER_ID"),
            ("Driving Licence MH1420110012345", "driving_licence", "IN_DRIVING_LICENCE"),
            ("CIN U74999DL2015PTC123456", "cin", "IN_CIN"),
            ("LLPIN AAB-1234", "llpin", "IN_LLPIN"),
            ("TAN ABCD12345E", "tan", "IN_TAN"),
            ("DIN 01234567", "din", "IN_DIN"),
            ("IEC 0505001234", "iec", "IN_IEC"),
            ("UTR 20240301123456789012", "utr", "IN_UTR"),
            ("Landline 022-12345678", "landline", "IN_LANDLINE"),
            ("PIN code 411001", "pincode", "IN_PINCODE"),
            ("ABHA 12-3456-7890-1234", "abha", "IN_ABHA"),
            ("ABHA address priya@abdm", "abha_address", "IN_ABHA_ADDRESS"),
            ("Name: Rahul Sharma", "name", "IN_NAME"),
            ("Address: 12 MG Road, Pune", "address", "IN_ADDRESS"),
        ]
        for text, klass, entity_type in cases:
            with self.subTest(text=text):
                item = [i for i in sp.detect(text) if i["class"] == klass][0]
                self.assertFalse(item["validated"])
                self.assertEqual(item["entity_type"], entity_type)
                self.assertEqual(sp.recognizer_by_id(klass).entity_type, entity_type)

    def test_priority_and_span_claiming(self):
        self.assertEqual(classes("IEC ABCDE1234F"), ["iec"])
        self.assertEqual(classes("PAN ABCDE1234F"), ["pan"])
        self.assertEqual(classes("UTR 20240301123456789012"), ["utr"])
        self.assertEqual(classes("20240301123456789012"), ["bank"])
        self.assertEqual(classes("Landline +91 80 2345 6789"), ["landline"])
        self.assertEqual(classes("+91 80 2345 6789"), ["mobile91"])
        self.assertEqual(classes("ABHA address priya@abdm"), ["abha_address"])
        self.assertEqual(classes("pay priya@okhdfcbank"), ["upi"])
        self.assertEqual(
            classes("Address: 12 MG Road, Pune 411001"),
            ["address", "pincode"],
        )

    def test_devanagari_digits_work_for_india_recognizers(self):
        pin = sp.detect("पता ४११००१")
        self.assertEqual([i["class"] for i in pin], ["pincode"])
        self.assertEqual(pin[0]["text"], "411001")
        self.assertEqual(pin[0]["strength"], "strong")

        din = sp.detect("DIN ०१२३४५६७")
        self.assertEqual([i["class"] for i in din], ["din"])
        self.assertEqual(din[0]["text"], "01234567")

        passport = sp.detect("Passport A१२३४५६७")
        self.assertEqual([i["class"] for i in passport], ["passport"])
        self.assertEqual(passport[0]["text"], "A1234567")
        self.assertEqual(passport[0]["strength"], "strong")

    def test_long_address_redacts_trailing_pincode_too(self):
        text = "Address: Flat 4B, Lotus Apartments, MG Road, Pune 411001"
        self.assertEqual(
            [(i["class"], i["text"]) for i in sp.detect(text)],
            [
                ("address", "Flat 4B, Lotus Apartments, MG Road, Pune"),
                ("pincode", "411001"),
            ],
        )
        self.assertEqual(sp.redact(text), "Address: <ADDRESS> <PINCODE>")

    def test_redaction_and_custom_placeholders(self):
        text = "Passport No: A1234567, CIN U74999DL2015PTC123456, PIN 411001"
        self.assertEqual(
            sp.redact(text),
            "Passport No: <PASSPORT>, CIN <CIN>, PIN <PINCODE>",
        )
        self.assertEqual(
            sp.redact(text, placeholder={"passport": "[P]", "pincode": "[Z]"}),
            "Passport No: [P], CIN <masked>, PIN [Z]",
        )

    def test_canonicalization_for_india_classes(self):
        self.assertEqual(sp.canonicalize("driving_licence", "mh-14-2011-0012345"), "MH1420110012345")
        self.assertEqual(sp.canonicalize("cin", "u74999dl2015ptc123456"), "U74999DL2015PTC123456")
        self.assertEqual(sp.canonicalize("abha_address", "Priya@ABDM"), "priya@abdm")
        self.assertEqual(sp.canonicalize("landline", "+91 022-1234-5678"), "2212345678")
        self.assertEqual(sp.canonicalize("name", " Rahul   Sharma "), "rahul sharma")

    def test_count_matches_includes_india_classes(self):
        result = sp.count_matches("Passport No: A1234567, Voter ID: ABC1234567")
        self.assertEqual(result["counts"], {"passport": 1, "voter_id": 1})
        self.assertEqual(result["strong_total"], 2)

    def test_new_patterns_do_not_backtrack_quadratically(self):
        # Quadratic behaviour on this corpus measured ~80s; the linear scan
        # takes ~3s on developer machines. The generous bound keeps the
        # linear/quadratic distinction unambiguous under machine load.
        text = "name " + "Ab " * 50000 + " address " + "a, " * 20000
        start = time.monotonic()
        sp.detect(text)
        self.assertLess(time.monotonic() - start, 10.0)


if __name__ == "__main__":
    unittest.main()
