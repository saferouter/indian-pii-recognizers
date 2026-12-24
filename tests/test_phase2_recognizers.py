"""Phase 2 recognizers: structural validators, context gating and spans."""

import datetime
import time
import unittest

from indian_pii import (
    CHECKSUM_CLASSES,
    CLASSES,
    ENTITY_TAXONOMY,
    PLACEHOLDERS,
    RECOGNIZER_BY_CLASS,
    RECOGNIZERS,
    REGEX,
    VALIDATORS,
    canonicalize,
    count_matches,
    detect,
    redact,
)
from indian_pii.validators import (
    abha_address_valid,
    abha_valid,
    address_valid,
    cin_valid,
    din_valid,
    dob_valid,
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


def classes(text):
    return [item.data_class for item in detect(text)]


class RegistryTest(unittest.TestCase):
    def test_taxonomy_and_registries_cover_every_class(self):
        self.assertEqual(tuple(r.data_class for r in RECOGNIZERS), CLASSES)
        self.assertEqual(set(RECOGNIZER_BY_CLASS), set(CLASSES))
        self.assertEqual(set(ENTITY_TAXONOMY), set(CLASSES))
        self.assertEqual(set(PLACEHOLDERS), set(CLASSES))
        self.assertEqual(set(REGEX), set(CLASSES))
        self.assertEqual(CHECKSUM_CLASSES, {"aadhaar", "creditcard", "gstin"})
        for spec in RECOGNIZERS:
            self.assertEqual(spec.validator, VALIDATORS.get(spec.data_class))
            self.assertEqual(spec.checksum_validated, spec.data_class in CHECKSUM_CLASSES)
            self.assertTrue(spec.placeholder)
            self.assertTrue(spec.entity_type.startswith("IN_"))
            self.assertTrue(spec.category)

    def test_new_structural_validators_are_not_checksum_classes(self):
        new_checksum_like = {
            "passport", "voter_id", "driving_licence", "cin", "llpin", "tan",
            "din", "iec", "utr", "landline", "pincode", "dob", "abha",
            "abha_address", "name", "address",
        }
        self.assertTrue(new_checksum_like <= set(RECOGNIZER_BY_CLASS))
        self.assertFalse(new_checksum_like & CHECKSUM_CLASSES)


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

    def test_dob(self):
        self.assertTrue(dob_valid("15/08/1990"))
        self.assertTrue(dob_valid("1990-08-15"))
        self.assertTrue(dob_valid("15 August 1990"))
        self.assertTrue(dob_valid("August 15, 1990"))
        self.assertTrue(dob_valid("29/02/1992"), "leap day")
        self.assertFalse(dob_valid("29/02/1991"), "not a leap year")
        self.assertFalse(dob_valid("31/02/1990"))
        self.assertFalse(dob_valid("15/08/1899"))
        self.assertFalse(dob_valid("15/08/" + str(datetime.date.today().year + 1)))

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
            ("DOB 15/08/1990", "dob", "15/08/1990"),
            ("date of birth: 1990-08-15", "dob", "1990-08-15"),
            ("janm tithi 15 August 1990", "dob", "15 August 1990"),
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
                found = detect(text)
                matching = [i for i in found if i.data_class == klass]
                self.assertTrue(matching, f"{klass} not detected in {text!r}")
                self.assertEqual(matching[0].text, match)
                self.assertEqual(matching[0].strength, "strong")
                self.assertEqual(text[matching[0].start:matching[0].end], match)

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
                found = detect(text)
                self.assertEqual([i.data_class for i in found], [klass])
                self.assertEqual(found[0].strength, "weak")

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
        # Names are a capitalised Latin-script heuristic in this phase;
        # lowercase Hinglish and regional-script names are deferred to the
        # optional NER layer rather than guessed from arbitrary lowercase
        # phrases.
        self.assertNotIn("name", classes("naam rahul sharma"))
        self.assertNotIn("name", classes("Name: rahul sharma"))

    def test_contextual_mobile_is_not_claimed_by_landline(self):
        self.assertEqual(
            [(i.data_class, i.strength) for i in detect("phone 98765 43210")],
            [("mobile", "strong")],
        )
        self.assertEqual(
            [(i.data_class, i.strength) for i in detect("phone +91 98765 43210")],
            [("mobile91", "strong")],
        )
        self.assertEqual(
            [(i.data_class, i.strength) for i in detect("phone 987-654-3210")],
            [("mobile", "strong")],
        )

    def test_arbitrary_numeric_strings_are_not_new_identifiers(self):
        for text in ("01234567", "411001", "15/08/1990", "1234567890"):
            with self.subTest(text=text):
                found = detect(text)
                self.assertFalse(
                    {"din", "pincode", "dob", "iec"} & {i.data_class for i in found},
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
        self.assertEqual(detect("Driving Licence ZZ1420110012345"), [])

    def test_longer_numeric_runs_are_not_partially_claimed(self):
        self.assertNotIn("pincode", classes("PIN 411001 2345"))
        self.assertNotIn("din", classes("DIN 01234567 89"))

    def test_new_classes_are_structural_not_checksum_validated(self):
        cases = [
            ("Passport No: A1234567", "passport"),
            ("Voter ID: ABC1234567", "voter_id"),
            ("Driving Licence MH1420110012345", "driving_licence"),
            ("CIN U74999DL2015PTC123456", "cin"),
            ("LLPIN AAB-1234", "llpin"),
            ("TAN ABCD12345E", "tan"),
            ("DIN 01234567", "din"),
            ("IEC 0505001234", "iec"),
            ("UTR 20240301123456789012", "utr"),
            ("Landline 022-12345678", "landline"),
            ("PIN code 411001", "pincode"),
            ("DOB 15/08/1990", "dob"),
            ("ABHA 12-3456-7890-1234", "abha"),
            ("ABHA address priya@abdm", "abha_address"),
            ("Name: Rahul Sharma", "name"),
            ("Address: 12 MG Road, Pune", "address"),
        ]
        for text, klass in cases:
            with self.subTest(text=text):
                item = [i for i in detect(text) if i.data_class == klass][0]
                self.assertFalse(item.validated)
                self.assertEqual(item.entity_type, "IN_" + klass.upper())
                self.assertEqual(
                    RECOGNIZER_BY_CLASS[klass].entity_type,
                    "IN_" + klass.upper(),
                )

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

    def test_devanagari_digits_work_for_new_recognizers(self):
        pin = detect("पता ४११००१")
        self.assertEqual([i.data_class for i in pin], ["pincode"])
        self.assertEqual(pin[0].text, "411001")
        self.assertEqual(pin[0].strength, "strong")

        dob = detect("जन्म १५/०८/१९९०")
        self.assertEqual([i.data_class for i in dob], ["dob"])
        self.assertEqual(dob[0].text, "15/08/1990")
        self.assertEqual(dob[0].strength, "strong")

        din = detect("DIN ०१२३४५६७")
        self.assertEqual([i.data_class for i in din], ["din"])
        self.assertEqual(din[0].text, "01234567")

        passport = detect("Passport A१२३४५६७")
        self.assertEqual([i.data_class for i in passport], ["passport"])
        self.assertEqual(passport[0].text, "A1234567")
        self.assertEqual(passport[0].strength, "strong")

    def test_long_address_redacts_trailing_pincode_too(self):
        text = "Address: Flat 4B, Lotus Apartments, MG Road, Pune 411001"
        self.assertEqual(
            [(i.data_class, i.text) for i in detect(text)],
            [
                ("address", "Flat 4B, Lotus Apartments, MG Road, Pune"),
                ("pincode", "411001"),
            ],
        )
        self.assertEqual(redact(text), "Address: <ADDRESS> <PINCODE>")

    def test_redaction_and_custom_placeholders(self):
        text = "Passport No: A1234567, CIN U74999DL2015PTC123456, PIN 411001"
        self.assertEqual(
            redact(text),
            "Passport No: <PASSPORT>, CIN <CIN>, PIN <PINCODE>",
        )
        self.assertEqual(
            redact(text, placeholder={"passport": "[P]", "pincode": "[Z]"}),
            "Passport No: [P], CIN <masked>, PIN [Z]",
        )

    def test_canonicalization_for_new_classes(self):
        self.assertEqual(canonicalize("driving_licence", "mh-14-2011-0012345"), "MH1420110012345")
        self.assertEqual(canonicalize("cin", "u74999dl2015ptc123456"), "U74999DL2015PTC123456")
        self.assertEqual(canonicalize("abha_address", "Priya@ABDM"), "priya@abdm")
        self.assertEqual(canonicalize("landline", "+91 022-1234-5678"), "2212345678")
        self.assertEqual(canonicalize("dob", " 15  August   1990 "), "15 August 1990")
        self.assertEqual(canonicalize("name", " Rahul   Sharma "), "rahul sharma")

    def test_count_matches_includes_new_classes(self):
        result = count_matches("Passport No: A1234567, Voter ID: ABC1234567")
        self.assertEqual(result["counts"], {"passport": 1, "voter_id": 1})
        self.assertEqual(result["strong_total"], 2)

    def test_new_patterns_do_not_backtrack_quadratically(self):
        text = "name " + "Ab " * 50000 + " address " + "a, " * 20000
        start = time.monotonic()
        detect(text)
        self.assertLess(time.monotonic() - start, 3.0)


if __name__ == "__main__":
    unittest.main()
