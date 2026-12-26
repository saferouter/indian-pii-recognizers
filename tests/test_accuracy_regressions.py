"""Accuracy regressions for the canonical recognizers.

Each case corresponds to a failure measured in the preserved historical
Phase 5 evaluation report (``evaluation/reports/report.json``), or guards
the true positives that the false-positive and punctuation fixes must not
weaken.  Cases run against the unified recognizer API.
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402
from saferouter_pii.regions.india.validators import (  # noqa: E402
    address_valid,
    name_valid,
)


def matches(text):
    return [
        (item["class"], item["text"], item["start"], item["end"], item["strength"])
        for item in sp.detect(text)
    ]


class BankFalsePositiveTest(unittest.TestCase):
    def test_non_pii_numeric_labels_are_not_bank_accounts(self):
        cases = [
            "Order ID 123456789012 was shipped yesterday.",
            '{"ts": 1700000000123, "level": "info", "msg": "cache warm"}',
            (
                "order_id,qty,amount\n"
                "1000012345,2,499\n"
                "1000012346,1,1299\n"
                "1000012347,5,99\n"
            ),
            (
                "date,utr,amount\n"
                "2024-03-01,123456789,1500.00\n"
                "2024-03-02,987654321,275.50\n"
            ),
        ]
        for text in cases:
            with self.subTest(text=text):
                # India-bank false-positive regression: scoped to the India
                # region (the legacy implementation had no other regions; in
                # the full scope a 9-digit cell is a valid Portuguese NIF).
                self.assertEqual(sp.detect(text, regions=["IN"]), [])

    def test_invalid_checksum_shapes_under_their_own_labels_are_not_bank(self):
        cases = [
            "Draft invoice carried 27AAACR5055K1Z8 and card 4111 1111 1111 1112.",
            "The form field asked for Aadhaar 2345 6789 0125 but it was blank.",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(sp.detect(text), [])

    def test_valid_bank_accounts_and_positive_context_still_win(self):
        self.assertEqual(
            matches("Account number 123456789012 belongs to the trust."),
            [("bank", "123456789012", 15, 27, "strong")],
        )
        self.assertEqual(
            matches("123456789012"),
            [("bank", "123456789012", 0, 12, "weak")],
        )
        # A trailing label does not retroactively describe the value.
        self.assertEqual(
            matches("Send payment to 123456789012. My reference is INV-9."),
            [("bank", "123456789012", 16, 28, "weak")],
        )
        # Explicit positive context overrides a nearby negative label.
        text = "Order ID 123456789012 was shipped; account 123456789012"
        self.assertEqual(
            [item for item in matches(text) if item[0] == "bank"],
            [
                ("bank", "123456789012", 9, 21, "strong"),
                ("bank", "123456789012", 43, 55, "strong"),
            ],
        )


class MobileFalsePositiveTest(unittest.TestCase):
    def test_tracking_and_reference_numbers_are_not_mobile(self):
        for text in [
            "Parcel tracking reference 8642751309 is in transit.",
            "Reference 9876501234 appears in the log.",
            "tracking 8642751309 shows the parcel in transit since Monday.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(sp.detect(text), [])

    def test_valid_bare_and_contextual_mobiles_are_preserved(self):
        self.assertEqual(
            matches("Her number is 9123456789; text her the venue."),
            [("mobile", "9123456789", 14, 24, "weak")],
        )
        self.assertEqual(
            matches("call 9876543210"),
            [("mobile", "9876543210", 5, 15, "strong")],
        )
        # A trailing "reference" does not make a preceding number non-PII.
        self.assertEqual(
            matches("Please message 9123456789 for reference"),
            [("mobile", "9123456789", 15, 25, "weak")],
        )


class IfscFalsePositiveTest(unittest.TestCase):
    def test_lowercase_sku_is_disqualified_but_real_ifsc_forms_survive(self):
        self.assertEqual(
            sp.detect("The SKU item0000001 shipped from the warehouse yesterday."),
            [],
        )
        # Bare lowercase shape is still a weak candidate; bank context makes
        # it strong. An uppercase IFSC prefix is strong on its own.
        self.assertEqual(matches("item0000001"), [("ifsc", "item0000001", 0, 11, "weak")])
        self.assertEqual(
            matches("neft hdfc0001234"),
            [("ifsc", "hdfc0001234", 5, 16, "strong")],
        )
        self.assertEqual(
            matches("SKU HDFC0001234"),
            [("ifsc", "HDFC0001234", 4, 15, "strong")],
        )


class AbhaAndPanFalsePositiveTest(unittest.TestCase):
    def test_batch_identifier_is_not_an_abha_number(self):
        self.assertEqual(
            sp.detect("Batch identifier 12-3456-7890-1234-56 appears on the label."),
            [],
        )
        self.assertEqual(
            matches("12-3456-7890-1234-56"),
            [("abha", "12-3456-7890-1234-56", 0, 20, "weak")],
        )
        self.assertEqual(
            matches("ABHA number 12-3456-7890-1234-56 is linked."),
            [("abha", "12-3456-7890-1234-56", 12, 32, "strong")],
        )

    def test_documentation_example_pan_with_invalid_holder_is_rejected(self):
        for text in [
            "Training slide: PAN format is ABCDE1234F.",
            "quoting ABCDE1234F as the format example in the training deck.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(sp.detect(text), [])

        # A valid holder type is still detected: documentation wording must
        # not become a blanket suppression of real PANs.
        self.assertEqual(
            matches("PAN format is ABCPJ1234F"),
            [("pan", "ABCPJ1234F", 14, 24, "strong")],
        )


class PunctuationSpanTest(unittest.TestCase):
    def test_name_and_address_spans_exclude_sentence_punctuation(self):
        self.assertEqual(
            matches("Customer name is Priya Verma."),
            [("name", "Priya Verma", 17, 28, "strong")],
        )
        self.assertEqual(
            matches("Address: 221B Baker Street, Mumbai."),
            [("address", "221B Baker Street, Mumbai", 9, 34, "strong")],
        )
        self.assertEqual(
            matches("Address: 12 M.G. Road, Pune."),
            [("address", "12 M.G. Road, Pune", 9, 27, "strong")],
        )
        self.assertEqual(
            matches("Name: Priya Verma. Next appointment."),
            [("name", "Priya Verma", 6, 17, "strong")],
        )
        self.assertEqual(
            matches(
                "Address: Flat 4B, Green Park Colony, Sector 12; City: Pune."
            ),
            [("address", "Flat 4B, Green Park Colony, Sector 12", 9, 46, "strong")],
        )

    def test_abbreviations_and_initials_inside_names_are_preserved(self):
        self.assertEqual(
            matches("Name: Dr. Rajesh Kumar."),
            [("name", "Dr. Rajesh Kumar", 6, 22, "strong")],
        )
        self.assertEqual(
            matches("Name: A. P. J. Kalam."),
            [("name", "A. P. J. Kalam", 6, 20, "strong")],
        )
        self.assertFalse(name_valid("Rahul Sharma."))
        self.assertFalse(address_valid("12 MG Road, Pune."))
        self.assertTrue(address_valid("12 MG Road, Pune"))


class IndicNameTest(unittest.TestCase):
    def test_devanagari_name_and_danda_span(self):
        self.assertEqual(
            matches("नाम: राहुल शर्मा"),
            [("name", "राहुल शर्मा", 5, 16, "strong")],
        )
        self.assertEqual(
            matches("नाम: राहुल शर्मा।"),
            [("name", "राहुल शर्मा", 5, 16, "strong")],
        )
        self.assertEqual(
            matches("🙂 Name: राहुल शर्मा"),
            [("name", "राहुल शर्मा", 8, 19, "strong")],
        )

    def test_other_supported_indic_scripts(self):
        cases = [
            ("নাম: রাহুল শর্মা", "রাহুল শর্মা"),
            ("ਨਾਮ: ਸਰਦਾਰ ਗੁਰਪ੍ਰੀਤ ਸਿੰਘ", "ਸਰਦਾਰ ਗੁਰਪ੍ਰੀਤ ਸਿੰਘ"),
            ("નામ: રાહુલ શર્મા", "રાહુલ શર્મા"),
            ("ନାମ: ରାହୁଲ ଶର୍ମା", "ରାହୁଲ ଶର୍ମା"),
            ("பெயர்: ராகுல் சர்மா", "ராகுல் சர்மா"),
            ("పేరు: రాహుల్ శర్మ", "రాహుల్ శర్మ"),
            ("ಹೆಸರು: ರಾಹುಲ್ ಶರ್ಮಾ", "ರಾಹುಲ್ ಶರ್ಮಾ"),
            ("പേര്: രാഹുൽ ശർമ", "രാഹുൽ ശർമ"),
            # Malayalam chillu form using ZWJ is also a common spelling.
            ("പേര്\u200d: രാഹുൽ ശർമ", "രാഹുൽ ശർമ"),
        ]
        for text, expected in cases:
            with self.subTest(language=expected):
                found = matches(text)
                self.assertEqual(len(found), 1, found)
                klass, surface, start, end, strength = found[0]
                self.assertEqual((klass, surface, strength), ("name", expected, "strong"))
                self.assertEqual(text[start:end], expected)
                self.assertTrue(name_valid(expected))

    def test_lowercase_hinglish_limit_remains_explicit(self):
        self.assertEqual(sp.detect("naam rahul sharma"), [])
        self.assertEqual(sp.detect("Name: rahul sharma"), [])
        # The shape validator accepts Latin case, matching the JS helper; the
        # detector's name pattern still requires capitalisation.
        self.assertTrue(name_valid("rahul sharma"))
        self.assertEqual(name_valid("Dr. Rajesh Kumar"), True)

    def test_name_and_address_redaction_preserve_punctuation(self):
        self.assertEqual(
            sp.redact("Customer name is Priya Verma."),
            "Customer name is <PERSON_NAME>.",
        )
        self.assertEqual(
            sp.redact("Address: 221B Baker Street, Mumbai."),
            "Address: <ADDRESS>.",
        )
        self.assertEqual(
            sp.redact("नाम: राहुल शर्मा।"),
            "नाम: <PERSON_NAME>।",
        )


if __name__ == "__main__":
    unittest.main()
