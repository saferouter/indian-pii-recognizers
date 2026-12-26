"""Global date-of-birth recognizer tests.

Mirrors ``js/global-dob.test.mjs`` so the Python and JavaScript rule sets
cannot drift apart silently.
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp

# ``global`` is a Python keyword, so import the DOB module dynamically.
import importlib as _importlib

_dob = _importlib.import_module("saferouter_pii.global.dob")
configure_dob = _dob.configure_dob
dob_config = _dob.dob_config
dob_date_valid = _dob.dob_date_valid
dob_disqualified = _dob.dob_disqualified
parse_date_of_birth = _dob.parse_date_of_birth
prepare_call_options = _dob._prepare_call_options
reset_dob_config = _dob.reset_dob_config


def classes(found):
    return [item["class"] for item in found]


def dob_matches(text, options=None):
    found = sp.detect(text, options) if options is not None else sp.detect(text)
    return [item for item in found if item["class"] == "dob"]


class DobTest(unittest.TestCase):
    def tearDown(self):
        reset_dob_config()

    # --- supported formats -------------------------------------------------

    def test_all_supported_formats(self):
        cases = [
            ("DOB 25/12/1990", "25/12/1990", "DD/MM/YYYY", "1990-12-25"),
            ("Date of birth: 12/25/1990", "12/25/1990", "MM/DD/YYYY", "1990-12-25"),
            ("born 1990-12-25", "1990-12-25", "YYYY-MM-DD", "1990-12-25"),
            ("DOB 1990/12/25", "1990/12/25", "YYYY/MM/DD", "1990-12-25"),
            ("DOB 25-12-1990", "25-12-1990", "DD-MM-YYYY", "1990-12-25"),
            ("DOB 12-25-1990", "12-25-1990", "MM-DD-YYYY", "1990-12-25"),
            ("DOB 25.12.1990", "25.12.1990", "DD.MM.YYYY", "1990-12-25"),
            ("DOB 1990.12.25", "1990.12.25", "YYYY.MM.DD", "1990-12-25"),
            ("DOB 25 December 1990", "25 December 1990", "DD Month YYYY", "1990-12-25"),
            ("DOB December 25, 1990", "December 25, 1990", "Month DD, YYYY", "1990-12-25"),
            ("DOB December 25 1990", "December 25 1990", "Month DD YYYY", "1990-12-25"),
            ("DOB 25-Dec-1990", "25-Dec-1990", "DD-MMM-YYYY", "1990-12-25"),
            ("DOB Dec 25, 1990", "Dec 25, 1990", "MMM DD, YYYY", "1990-12-25"),
            ("DOB 25 Dec 1990", "25 Dec 1990", "DD MMM YYYY", "1990-12-25"),
            ("DOB Dec 25 1990", "Dec 25 1990", "MMM DD YYYY", "1990-12-25"),
        ]
        for text, original, date_format, canonical in cases:
            with self.subTest(text=text):
                found = dob_matches(text)
                self.assertEqual(len(found), 1)
                match = found[0]
                self.assertEqual(match["text"], original)
                self.assertEqual(match["original"], original)
                self.assertEqual(match["date_format"], date_format)
                self.assertEqual(match["date_ambiguous"], False)
                self.assertEqual(match["canonical"], canonical)
                self.assertEqual(match["validated"], True)

    def test_local_language_month_names(self):
        cases = [
            ("DOB 25 décembre 1990", "1990-12-25"),
            ("DOB 25. Dezember 1990", "1990-12-25"),
            ("DOB 25 gennaio 1990", "1990-01-25"),
            ("DOB 25 agosto 1990", "1990-08-25"),
            ("DOB 25 दिसंबर 1990", "1990-12-25"),
            ("DOB 25 grudnia 1990", "1990-12-25"),
            ("DOB 25 maart 1990", "1990-03-25"),
        ]
        for text, canonical in cases:
            with self.subTest(text=text):
                found = dob_matches(text)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["canonical"], canonical)
                self.assertEqual(found[0]["date_format"], "DD Month YYYY")

    def test_year_first_fallback_to_year_day_month(self):
        found = dob_matches("DOB 1990/25/12")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["canonical"], "1990-12-25")
        self.assertEqual(found[0]["date_format"], "YYYY/DD/MM")
        self.assertEqual(found[0]["date_ambiguous"], False)

    # --- ambiguity ---------------------------------------------------------

    def test_ambiguous_date_keeps_no_canonical_value(self):
        found = dob_matches("DOB 04/05/1990")
        self.assertEqual(len(found), 1)
        match = found[0]
        self.assertEqual(match["text"], "04/05/1990")
        self.assertEqual(match["original"], "04/05/1990")
        self.assertIsNone(match["canonical"])
        self.assertEqual(match["date_ambiguous"], True)
        self.assertEqual(match["date_format"], "DD/MM/YYYY|MM/DD/YYYY")
        self.assertEqual(match["strength"], "strong")
        self.assertEqual(sp.redact("DOB 04/05/1990"), "DOB <DATE_OF_BIRTH>")
        self.assertIsNone(sp.canonicalize("dob", "04/05/1990"))

    def test_equal_day_and_month_is_unambiguous(self):
        match = dob_matches("DOB 05/05/1990")[0]
        self.assertEqual(match["canonical"], "1990-05-05")
        self.assertEqual(match["date_ambiguous"], False)
        self.assertEqual(match["date_format"], "DD/MM/YYYY")

    def test_values_over_twelve_resolve_the_ordering(self):
        self.assertEqual(dob_matches("DOB 13/05/1990")[0]["canonical"], "1990-05-13")
        self.assertEqual(dob_matches("DOB 13/05/1990")[0]["date_format"], "DD/MM/YYYY")
        self.assertEqual(dob_matches("DOB 05/13/1990")[0]["canonical"], "1990-05-13")
        self.assertEqual(dob_matches("DOB 05/13/1990")[0]["date_format"], "MM/DD/YYYY")

    def test_configuration_pins_the_reading(self):
        configure_dob({"day_first": True})
        day_first = dob_matches("DOB 04/05/1990")[0]
        self.assertEqual(day_first["canonical"], "1990-05-04")
        self.assertEqual(day_first["date_format"], "DD/MM/YYYY")
        self.assertEqual(day_first["date_ambiguous"], False)

        configure_dob({"day_first": False})
        month_first = dob_matches("DOB 04/05/1990")[0]
        self.assertEqual(month_first["canonical"], "1990-04-05")
        self.assertEqual(month_first["date_format"], "MM/DD/YYYY")
        self.assertEqual(month_first["date_ambiguous"], False)

        reset_dob_config()
        self.assertIsNone(dob_config()["day_first"])
        self.assertEqual(dob_matches("DOB 04/05/1990")[0]["date_ambiguous"], True)

    # --- calendar validation ----------------------------------------------

    def test_leap_years_and_month_lengths(self):
        self.assertTrue(dob_date_valid("29/02/1992"))
        self.assertTrue(dob_date_valid("29/02/2000"))
        self.assertFalse(dob_date_valid("29/02/1991"))
        self.assertFalse(dob_date_valid("29/02/1900"))
        self.assertEqual(len(dob_matches("DOB 29/02/1992")), 1)
        self.assertEqual(len(dob_matches("DOB 29/02/1991")), 0)
        self.assertEqual(len(dob_matches("DOB 29/02/1900")), 0)
        for invalid in ("31/02/1990", "31/04/1990", "32/12/1990", "00/13/1990"):
            with self.subTest(invalid=invalid):
                self.assertEqual(len(dob_matches(f"DOB {invalid}")), 0)
                self.assertFalse(dob_date_valid(invalid))

    def test_two_digit_years_and_missing_years(self):
        for text in (
            "DOB 25/12/90", "DOB 25/12", "DOB 25 December", "DOB Dec 25",
            "DOB 25-Dec-90", "DOB 12/90", "DOB 1990",
        ):
            with self.subTest(text=text):
                self.assertEqual(len(dob_matches(text)), 0)

    def test_future_dates_rejected_unless_allowed(self):
        import datetime

        now = datetime.date(2026, 12, 26)
        configure_dob({"now": now})
        self.assertEqual(len(dob_matches("DOB 15/08/2030")), 0)
        self.assertFalse(dob_date_valid("15/08/2030"))
        self.assertEqual(len(dob_matches("DOB 15/08/2020")), 1)
        self.assertEqual(len(dob_matches("DOB 15/08/1899")), 1)

        configure_dob({"now": now, "allow_future": True})
        self.assertEqual(len(dob_matches("DOB 15/08/2030")), 1)

    def test_age_plausibility_is_opt_in_and_configurable(self):
        import datetime

        now = datetime.date(2026, 12, 26)
        configure_dob({"now": now, "min_age": 18, "max_age": 100})
        self.assertEqual(len(dob_matches("DOB 15/08/1990")), 1)
        self.assertEqual(len(dob_matches("DOB 15/08/2010")), 0)
        self.assertEqual(len(dob_matches("DOB 15/08/1900")), 0)
        ambiguous = dob_matches("DOB 04/05/2000")[0]
        self.assertEqual(ambiguous["date_ambiguous"], True)
        self.assertIsNone(ambiguous["canonical"])
        configure_dob({"now": now, "min_age": 18})
        self.assertEqual(len(dob_matches("DOB 04/05/2010")), 0)

    # --- context -----------------------------------------------------------

    def test_bare_valid_date_is_not_a_dob(self):
        for text in ("25/12/1990", "1990-12-25", "25 December 1990"):
            with self.subTest(text=text):
                self.assertEqual(sp.detect(text), [])
                self.assertEqual(sp.detect(text, {"classes": ["dob"]}), [])

    def test_labels_control_strength(self):
        self.assertEqual(dob_matches("DOB 25/12/1990")[0]["strength"], "strong")
        self.assertEqual(dob_matches("D.O.B. 25/12/1990")[0]["strength"], "strong")
        self.assertEqual(dob_matches("Date of birth 25/12/1990")[0]["strength"], "strong")
        self.assertEqual(dob_matches("Birth date: 25/12/1990")[0]["strength"], "strong")
        self.assertEqual(dob_matches("janm tithi 15 August 1990")[0]["strength"], "strong")
        self.assertEqual(dob_matches("जन्म तिथि: 15/08/1990")[0]["strength"], "strong")
        self.assertEqual(dob_matches("born 25/12/1990")[0]["strength"], "weak")
        self.assertEqual(dob_matches("जन्म २५/१२/१९९०")[0]["strength"], "weak")

    def test_transactional_labels_are_not_dob(self):
        for text in (
            "Invoice date: 25/12/1990",
            "Transaction date: 25/12/1990",
            "Booking date 25/12/1990",
            "Expiry 25/12/1990",
            "Expiry date: 25/12/1990",
            "Valid until 25/12/1990",
            "Issued on 25/12/1990",
            "Appointment date 25/12/1990",
            "Order date: 25/12/1990",
            "Employment date 25/12/1990",
        ):
            with self.subTest(text=text):
                self.assertEqual(len(dob_matches(text)), 0)

    def test_negative_label_closer_than_dob_label_suppresses(self):
        found = sp.detect("DOB: 25/12/1990. Expiry date: 04/05/1990")
        self.assertEqual([item["text"] for item in found], ["25/12/1990"])
        found = sp.detect("Invoice date: 01/01/1990. DOB: 25/12/1990")
        self.assertEqual([item["text"] for item in found], ["25/12/1990"])

    # --- repeated identical dates ------------------------------------------

    def test_repeated_identical_dates_are_associated_with_their_own_label(self):
        # A window.indexOf-based association used to attribute the wrong
        # occurrence, disqualifying the labelled date or keeping the
        # transactional one.
        first = "DOB: 01/02/1990; Invoice date: 01/02/1990"
        found = dob_matches(first)
        self.assertEqual(len(found), 1, first)
        self.assertEqual(found[0]["start"], first.index("01/02/1990"))
        self.assertEqual(found[0]["text"], "01/02/1990")
        self.assertEqual(found[0]["strength"], "strong")
        self.assertEqual(found[0]["date_ambiguous"], True)
        self.assertIsNone(found[0]["canonical"])

        second = "Invoice date: 01/02/1990; DOB: 01/02/1990"
        found = dob_matches(second)
        self.assertEqual(len(found), 1, second)
        self.assertEqual(found[0]["start"], second.rindex("01/02/1990"))
        self.assertEqual(found[0]["strength"], "strong")

        expiry = "DOB: 01/02/1990; Expiry date: 01/02/1990"
        found = dob_matches(expiry)
        self.assertEqual(len(found), 1, expiry)
        self.assertEqual(found[0]["start"], expiry.index("01/02/1990"))
        self.assertEqual(
            sp.redact(expiry), "DOB: <DATE_OF_BIRTH>; Expiry date: 01/02/1990"
        )

    # --- strength is label-specific ----------------------------------------

    def test_strength_follows_the_label_of_the_specific_date(self):
        cases = [
            ("Date of birth: 13/05/1990; born 15/08/1990", ("strong", "weak")),
            ("Born 13/05/1990; DOB 15/08/1990", ("weak", "strong")),
            ("DOB: 13/05/1990. Born 15/08/1990", ("strong", "weak")),
            ("जन्म 13/05/1990; जन्म तिथि 15/08/1990", ("weak", "strong")),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                found = dob_matches(text)
                self.assertEqual(len(found), 2)
                self.assertEqual(
                    tuple(item["strength"] for item in found), expected
                )

    # --- configuration isolation -------------------------------------------

    def test_per_call_recognizer_options_override_module_configuration(self):
        found = dob_matches(
            "DOB 04/05/1990",
            {"recognizer_options": {"dob": {"day_first": True}}},
        )[0]
        self.assertEqual(found["canonical"], "1990-05-04")
        self.assertEqual(found["date_format"], "DD/MM/YYYY")
        self.assertEqual(found["date_ambiguous"], False)

        found = dob_matches(
            "DOB 04/05/1990",
            {"recognizer_options": {"dob": {"day_first": False}}},
        )[0]
        self.assertEqual(found["canonical"], "1990-04-05")
        self.assertEqual(found["date_format"], "MM/DD/YYYY")

        # The alias is accepted as the options key too.
        found = dob_matches(
            "DOB 04/05/1990",
            {"recognizer_options": {"date_of_birth": {"day_first": True}}},
        )[0]
        self.assertEqual(found["canonical"], "1990-05-04")

        # The keyword-only form is accepted as well.
        found = sp.detect(
            "DOB 04/05/1990", recognizer_options={"dob": {"day_first": True}}
        )
        self.assertEqual(found[0]["canonical"], "1990-05-04")

        # Without per-call options the ambiguous default is untouched.
        found = dob_matches("DOB 04/05/1990")[0]
        self.assertIsNone(found["canonical"])
        self.assertEqual(found["date_ambiguous"], True)
        self.assertIsNone(dob_config()["day_first"])

    def test_per_call_options_take_precedence_and_do_not_leak(self):
        configure_dob({"day_first": True})
        self.assertEqual(dob_matches("DOB 04/05/1990")[0]["canonical"], "1990-05-04")
        self.assertEqual(
            dob_matches(
                "DOB 04/05/1990",
                {"recognizer_options": {"dob": {"day_first": False}}},
            )[0]["canonical"],
            "1990-04-05",
        )
        # The module-wide configuration is unchanged by the per-call override.
        self.assertEqual(dob_config()["day_first"], True)
        self.assertEqual(dob_matches("DOB 04/05/1990")[0]["canonical"], "1990-05-04")

    def test_age_bound_configuration_is_isolated_per_call(self):
        import datetime

        now = datetime.date(2026, 12, 26)
        configure_dob({"now": now, "min_age": 18, "max_age": 100})
        self.assertEqual(len(dob_matches("DOB 15/08/2010")), 0)
        self.assertEqual(
            len(dob_matches(
                "DOB 15/08/2010",
                {"recognizer_options": {"dob": {"min_age": None, "max_age": None}}},
            )),
            1,
        )
        self.assertEqual(len(dob_matches("DOB 15/08/2010")), 0)

        # Two calls with different per-call bounds never influence each other.
        restricted = lambda: dob_matches(
            "DOB 15/08/2010",
            {"recognizer_options": {"dob": {"min_age": 18, "max_age": 100}}},
        )
        unrestricted = lambda: dob_matches(
            "DOB 15/08/2010",
            {"recognizer_options": {"dob": {"min_age": None, "max_age": None}}},
        )
        for round_ in range(2):
            self.assertEqual(len(restricted()), 0, round_)
            self.assertEqual(len(unrestricted()), 1, round_)

    def test_recognizer_options_are_validated(self):
        with self.assertRaises(TypeError):
            sp.detect("DOB 25/12/1990", {"recognizer_options": {"dob": {"nope": 1}}})
        with self.assertRaises(ValueError):
            sp.detect("DOB 25/12/1990", {"recognizer_options": {"not_a_recognizer": {}}})
        with self.assertRaises(TypeError):
            sp.detect("DOB 25/12/1990", {"recognizer_options": {"dob": "nope"}})

    def test_configuration_is_replaced_atomically(self):
        # configure_dob binds a freshly constructed mapping instead of
        # mutating the shared dictionary in place, so references held by
        # in-flight callers keep their original view.
        before = dob_config()
        self.assertIsNone(before["day_first"])
        configure_dob({"day_first": True})
        self.assertEqual(before["day_first"], None)
        self.assertEqual(dob_config()["day_first"], True)
        reset_dob_config()
        self.assertEqual(before["day_first"], None)
        self.assertIsNone(dob_config()["day_first"])

    def test_boolean_age_limits_are_rejected(self):
        # Python's bool is an int subclass; reject it explicitly so
        # min_age=True cannot slip through where JavaScript rejects it.
        for key in ("min_age", "max_age"):
            for value in (True, False):
                with self.subTest(key=key, value=value):
                    with self.assertRaises(TypeError):
                        configure_dob({key: value})
        with self.assertRaises(TypeError):
            sp.detect(
                "DOB 25/12/1990",
                {"recognizer_options": {"dob": {"min_age": True}}},
            )
        with self.assertRaises(TypeError):
            sp.detect("DOB 25/12/1990", recognizer_options={"dob": {"max_age": False}})

    def test_effective_configuration_is_snapshotted_once_per_call(self):
        configure_dob({"day_first": True, "min_age": 21})
        snapshot = prepare_call_options({"max_age": 80})
        self.assertEqual(
            snapshot,
            {
                "day_first": True,
                "allow_future": False,
                "min_age": 21,
                "max_age": 80,
                "now": None,
            },
        )
        # The snapshot is detached from later module-wide changes.
        configure_dob({"day_first": False})
        self.assertEqual(snapshot["day_first"], True)

    def test_module_configuration_is_snapshotted_per_detection_call(self):
        # A concurrent configure_dob() must not make hooks of one detect()
        # call inherit different shared defaults; the engine resolves the
        # effective configuration once per recognizer per call.
        import threading
        import time

        text = "DOB 04/05/1990"
        states = ((None, None), (True, "1990-05-04"), (False, "1990-04-05"))
        stop = threading.Event()

        def flipper():
            index = 0
            while not stop.is_set():
                configure_dob({"day_first": states[index % 3][0]})
                index += 1
                time.sleep(0.0005)

        thread = threading.Thread(target=flipper)
        thread.start()
        try:
            for _ in range(150):
                for match in dob_matches(text):
                    if match["date_ambiguous"]:
                        self.assertIsNone(match["canonical"])
                        self.assertEqual(
                            match["date_format"], "DD/MM/YYYY|MM/DD/YYYY"
                        )
                    else:
                        self.assertIsNotNone(match["canonical"])
                        self.assertIn(
                            match["canonical"], ("1990-05-04", "1990-04-05")
                        )
                        self.assertNotIn("|", match["date_format"])
        finally:
            stop.set()
            thread.join()
            reset_dob_config()

    def test_disqualification_needs_the_engine_match_context(self):
        # Legacy/direct calls without position information cannot attribute
        # the date to a label and stay fail-open (the engine always supplies
        # context).
        self.assertFalse(dob_disqualified("25/12/1990", "Invoice date: 25/12/1990"))

    # --- unicode digits and offsets ----------------------------------------

    def test_unicode_digits_with_original_offsets(self):
        text = "जन्म तिथि १५/०८/१९९०"
        found = sp.detect(text)
        self.assertEqual(classes(found), ["dob"])
        match = found[0]
        self.assertEqual(match["text"], "15/08/1990")
        self.assertEqual(match["original"], "15/08/1990")
        self.assertEqual(match["canonical"], "1990-08-15")
        # Devanagari digits are 1:1, so the span still slices the source text.
        self.assertEqual((match["start"], match["end"]), (10, 20))
        self.assertEqual(text[match["start"]:match["end"]], "१५/०८/१९९०")

    def test_source_text_is_preserved(self):
        text = "DOB: 25/12/1990; PAN ABCDE1234F"
        found = sp.detect(text)
        self.assertEqual(
            [(item["class"], item["start"], item["end"], item["text"]) for item in found],
            [("dob", 5, 15, "25/12/1990"), ("pan", 21, 31, "ABCDE1234F")],
        )
        self.assertEqual(sp.redact(text), "DOB: <DATE_OF_BIRTH>; PAN <PAN>")

    # --- parse helper and metadata -----------------------------------------

    def test_parse_date_of_birth(self):
        self.assertEqual(
            parse_date_of_birth("25/12/1990"),
            {
                "year": 1990,
                "day": 25,
                "month": 12,
                "first": 25,
                "second": 12,
                "ambiguous": False,
                "year_first": False,
                "format": "DD/MM/YYYY",
            },
        )
        ambiguous = parse_date_of_birth("04/05/1990")
        self.assertEqual(ambiguous["ambiguous"], True)
        self.assertIsNone(ambiguous["day"])
        self.assertIsNone(ambiguous["month"])
        self.assertIsNone(parse_date_of_birth("25/12/90"))
        self.assertIsNone(parse_date_of_birth("31/02/1990"))
        self.assertTrue(dob_date_valid("15/08/1990"))

    def test_recognizer_metadata_and_india_removal(self):
        meta = sp.get_recognizer("dob")
        self.assertEqual(meta["entity_type"], "DATE_OF_BIRTH")
        self.assertEqual(meta["category"], "personal")
        self.assertEqual(meta["region"], "GLOBAL")
        self.assertEqual(meta["countries"], [])
        self.assertEqual(meta["sensitivity"], "high")
        self.assertTrue(meta["context_required"])
        self.assertFalse(meta["checksum_validated"])
        self.assertEqual(meta["aliases"], ["date_of_birth"])
        self.assertEqual(meta["placeholder"], "<DATE_OF_BIRTH>")
        india_ids = [item["id"] for item in sp.get_recognizers(
            regions=["IN"], include_global=False)]
        self.assertNotIn("dob", india_ids)


if __name__ == "__main__":
    unittest.main()
