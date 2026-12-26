"""Unified API contract tests for the refactored Python package."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402


REGIONS = ("GLOBAL", "IN", "US", "SG", "EU")


def ids(items):
    return [item["id"] for item in items]


def classes(found):
    return [item["class"] for item in found]


class RegistryAndFiltersTest(unittest.TestCase):
    def test_registry_shape_and_metadata(self):
        live = sp.get_recognizers()
        self.assertEqual(len(live), 53)
        self.assertEqual(sp.known_regions(), REGIONS)
        self.assertEqual(
            sp.known_countries(),
            ("BE", "DE", "ES", "FI", "FR", "IN", "IT", "NL", "PL", "PT", "SE", "SG", "US"),
        )
        self.assertEqual(len({item["id"] for item in live}), 53)
        counts = {}
        for item in live:
            counts[item["region"]] = counts.get(item["region"], 0) + 1
        self.assertEqual(counts, {"GLOBAL": 5, "IN": 23, "US": 8, "SG": 6, "EU": 11})
        self.assertEqual([item["priority"] for item in live], sorted(item["priority"] for item in live))
        fields = {
            "id", "entity_type", "category", "region", "countries", "sensitivity",
            "context_required", "checksum_validated", "requires_at",
            "is_business_identifier", "aliases", "placeholder", "description", "priority",
        }
        for item in live:
            self.assertEqual(set(item), fields)
            self.assertTrue(item["description"])
            self.assertTrue(item["placeholder"].startswith("<") and item["placeholder"].endswith(">"))
            self.assertRegex(item["placeholder"], r"^<[A-Z][A-Z0-9_]*>$")
            if item["region"] == "GLOBAL":
                if item["id"] == "iban":
                    self.assertIn("DE", item["countries"])
                    self.assertIn("FR", item["countries"])
                else:
                    self.assertEqual(item["countries"], [])
            else:
                self.assertTrue(item["countries"])
                self.assertIn(item["region"], REGIONS)
                for country in item["countries"]:
                    self.assertIn(country, sp.known_countries())

    def test_region_country_and_class_selection(self):
        def n(**kwargs):
            return len(sp.get_recognizers(**kwargs))

        self.assertEqual(n(), 53)
        self.assertEqual(n(regions=["IN"]), 23 + 5)
        self.assertEqual(n(regions=["IN"], include_global=False), 23)
        self.assertEqual(n(regions=["US"]), 8 + 5)
        self.assertEqual(n(countries=["US"]), 8 + 5)
        self.assertEqual(n(regions=["SG"]), 6 + 5)
        self.assertEqual(n(countries=["SG"]), 6 + 5)
        self.assertEqual(n(regions=["EU"]), 11 + 5)
        self.assertEqual(n(regions=["EU"], include_global=False), 11)
        self.assertEqual(n(countries=["DE"]), 1 + 5)
        self.assertEqual(n(countries=["DE"], include_global=False), 1)
        self.assertEqual(n(countries=["DE", "FR"]), 2 + 5)
        self.assertEqual(n(countries=["IN", "US"]), 23 + 8 + 5)
        # A region and a country filter are unioned, not intersected.
        self.assertEqual(n(regions=["IN"], countries=["DE"]), 23 + 1 + 5)
        self.assertEqual(n(regions=["IN"], countries=["DE"], include_global=False), 24)
        # Class filters intersect the scope and canonicalise aliases.
        self.assertEqual(ids(sp.get_recognizers(classes=["pan"])), ["pan"])
        self.assertEqual(ids(sp.get_recognizers(classes=["creditcard"])), ["credit_card"])
        self.assertEqual(ids(sp.get_recognizers(classes=["email"])), ["email"])
        self.assertEqual(
            ids(sp.get_recognizers(regions=["IN"], classes=["pan", "email"])),
            ["email", "pan"],
        )
        self.assertEqual(ids(sp.get_recognizers(regions=["IN"], classes=["pan", "ssn"])), ["pan"])
        self.assertEqual(
            ids(sp.get_recognizers(regions=["EU"], classes=["steuer_id", "nir"])),
            ["nir", "steuer_id"],
        )
        self.assertEqual(
            ids(sp.get_recognizers(countries=["US"], classes=["ssn", "us_phone"])),
            ["ssn", "us_phone"],
        )

    def test_empty_filters_select_nothing_from_that_dimension(self):
        self.assertEqual(sp.get_recognizers(classes=[]), [])
        self.assertEqual(sp.detect("mail a@example.com PAN ABCDE1234F", classes=[]), [])
        self.assertEqual(ids(sp.get_recognizers(regions=[])), ["email", "credit_card", "iban", "dob", "phone"])
        self.assertEqual(sp.get_recognizers(regions=[], include_global=False), [])
        self.assertEqual(ids(sp.get_recognizers(countries=[])), ["email", "credit_card", "iban", "dob", "phone"])
        self.assertEqual(sp.get_recognizers(countries=[], include_global=False), [])
        self.assertEqual(sp.get_recognizers(regions=[], countries=[], include_global=False), [])
        self.assertEqual(
            classes(sp.detect("mail a@example.com", regions=[])),
            ["email"],
            "global recognizers stay eligible unless excluded",
        )
        self.assertEqual(sp.detect("mail a@example.com", regions=[], include_global=False), [])

    def test_string_filters_and_camel_case_global_option(self):
        self.assertEqual(len(sp.get_recognizers(regions="IN")), 28)
        self.assertEqual(len(sp.get_recognizers(countries="DE")), 6)
        self.assertEqual(ids(sp.get_recognizers(classes="pan")), ["pan"])
        self.assertEqual(ids(sp.get_recognizers(classes="creditcard")), ["credit_card"])
        self.assertEqual(len(sp.get_recognizers(countries=["DE"], include_global=False)), 1)
        self.assertEqual(len(sp.get_recognizers({"regions": "IN", "includeGlobal": False})), 23)
        self.assertEqual(
            classes(sp.detect("mail a@example.com", {"regions": "IN", "includeGlobal": False})),
            [],
        )

    def test_invalid_filters_and_options_fail_loudly(self):
        with self.assertRaises(ValueError):
            sp.get_recognizers(regions=["XX"])
        with self.assertRaises(ValueError):
            sp.get_recognizers(countries=["XX"])
        with self.assertRaises(ValueError):
            sp.get_recognizers(countries=["EU"])
        with self.assertRaises(ValueError):
            sp.detect("PAN ABCDE1234F", classes=["bogus"])
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", classes=42)
        with self.assertRaises(ValueError):
            sp.detect("PAN ABCDE1234F", {"unknown": True})
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", {"classes": ["pan"]}, classes=["pan"])
        with self.assertRaises(TypeError):
            sp.get_recognizers({"includeGlobal": False, "include_global": False})
        with self.assertRaises(TypeError):
            sp.detect("PAN ABCDE1234F", {"regions": ["IN"]}, regions=["US"])

    def test_registry_aliases_and_canonicalize(self):
        found = sp.detect("card 4111 1111 1111 1111", classes=["creditcard"])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["class"], "credit_card")
        self.assertEqual(
            classes(sp.detect("card 4111 1111 1111 1111", {"classes": ["creditcard"]})),
            ["credit_card"],
        )
        self.assertEqual(sp.count_matches("card 4111 1111 1111 1111", classes="creditcard")["counts"], {"credit_card": 1})
        self.assertEqual(
            sp.redact("card 4111 1111 1111 1111", classes="creditcard"),
            "card <CREDIT_CARD>",
        )
        self.assertEqual(sp.canonicalize("creditcard", "4111 1111 1111 1111"), "4111111111111111")
        self.assertEqual(sp.canonicalize("credit_card", "4111 1111 1111 1111"), "4111111111111111")
        self.assertEqual(sp.get_recognizer("creditcard")["id"], "credit_card")
        with self.assertRaises(KeyError):
            sp.canonicalize("not_a_class", "x")
        with self.assertRaises(KeyError):
            sp.get_recognizer("not_a_class")

    def test_result_contract(self):
        found = sp.detect("PAN ABCDE1234F", regions=["IN"])
        self.assertEqual(len(found), 1)
        match = found[0]
        self.assertEqual(
            set(match),
            {
                "class", "entity_type", "category", "region", "countries",
                "start", "end", "text", "strength", "validated", "canonical", "placeholder",
            },
        )
        self.assertEqual(match["class"], "pan")
        self.assertEqual(match["entity_type"], "IN_PAN")
        self.assertEqual(match["category"], "tax_business")
        self.assertEqual(match["region"], "IN")
        self.assertEqual(match["countries"], ["IN"])
        self.assertEqual(match["text"], "ABCDE1234F")
        self.assertEqual(match["strength"], "strong")
        self.assertFalse(match["validated"])
        self.assertEqual(match["canonical"], "ABCDE1234F")
        self.assertEqual(match["placeholder"], "<PAN>")
        self.assertEqual(match["start"], 4)
        self.assertEqual(match["end"], 14)
        # There are no legacy attribute aliases: results are dictionaries.
        self.assertFalse(hasattr(match, "data_class"))
        self.assertFalse(hasattr(match, "entity_type"))
        with self.assertRaises(AttributeError):
            match.data_class

    def test_validation_strength_and_canonicalisation_are_distinct(self):
        valid_checksum = sp.detect("aadhaar 2345 6789 0124", countries=["IN"])[0]
        self.assertTrue(valid_checksum["validated"])
        self.assertEqual(valid_checksum["strength"], "strong")
        structural_strong = sp.detect("PAN ABCPJ1234F", countries=["IN"])[0]
        self.assertFalse(structural_strong["validated"], "PAN has no checksum here")
        self.assertEqual(structural_strong["strength"], "strong")
        weak = sp.detect("123456789012", {"countries": ["IN"], "include_global": False})[0]
        self.assertEqual(weak["class"], "bank")
        self.assertEqual(weak["strength"], "weak")
        self.assertFalse(weak["validated"])
        checksum = sp.detect("routing 021000021", countries=["US"])[0]
        self.assertEqual(checksum["class"], "us_routing_number")
        self.assertTrue(checksum["validated"])
        self.assertEqual(checksum["strength"], "strong")
        self.assertEqual(sp.canonicalize("iban", "de89 3704 0044 0532 0130 00"), "DE89370400440532013000")
        self.assertEqual(sp.canonicalize("sg_phone", "+65 8123 4567"), "81234567")
        self.assertEqual(sp.canonicalize("us_passport", "c12345678"), "C12345678")
        self.assertEqual(sp.canonicalize("national_register_number", " 85073003328 "), "85073003328")

    def test_offsets_and_unicode_digits(self):
        text = "🙂 aadhaar २३४५ ६७८९ ०१२४ and 123"
        found = sp.detect(text, countries=["IN"], classes=["aadhaar"])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["start"], 10)
        self.assertEqual(text[found[0]["start"]:found[0]["end"]], "२३४५ ६७८९ ०१२४")
        self.assertEqual(found[0]["text"], "2345 6789 0124")
        self.assertEqual(sp.detect("", classes=["pan"]), [])
        self.assertEqual(sp.detect(None, classes=["pan"]), [])

    def test_redaction_modes_and_filters(self):
        text = "Mail a@example.com, PAN ABCDE1234F, SSN 123-45-6789"
        self.assertEqual(
            sp.redact(text, regions=["IN"]),
            "Mail <EMAIL_ADDRESS>, PAN <PAN>, SSN <BANK_ACCOUNT>",
        )
        self.assertEqual(
            sp.redact(text, regions=["US"]),
            "Mail <EMAIL_ADDRESS>, PAN ABCDE1234F, SSN <US_SSN>",
        )
        self.assertEqual(
            sp.redact(text, "[X]", regions=["IN"]),
            "Mail [X], PAN [X], SSN [X]",
        )
        self.assertEqual(
            sp.redact(text, {"email": "[E]", "pan": "[P]"}, regions=["IN"]),
            "Mail [E], PAN [P], SSN <masked>",
        )
        self.assertEqual(
            sp.redact(text, {"regions": ["IN"], "classes": ["pan"]}),
            "Mail a@example.com, PAN <PAN>, SSN 123-45-6789",
        )
        self.assertEqual(sp.redact("", regions=["IN"]), "")
        self.assertEqual(sp.redact("nothing", regions=["IN"]), "nothing")
        self.assertEqual(
            sp.redact("PAN ABCDE1234F", regions=["IN"], include_global=False),
            "PAN <PAN>",
        )

    def test_count_matches_matches_detect(self):
        text = "Mail a@example.com, PAN ABCDE1234F, SSN 123-45-6789"
        result = sp.count_matches(text, regions=["IN"])
        # The 9-digit hyphenated SSN shape is still a weak Indian bank
        # candidate under an India-only filter; with every region enabled
        # the higher-priority US SSN claims it.
        self.assertEqual(result["counts"], {"email": 1, "pan": 1, "bank": 1})
        self.assertEqual(result["strong_counts"], {"email": 1, "pan": 1})
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["strong_total"], 2)
        all_result = sp.count_matches(text)
        self.assertEqual(all_result["counts"], {"email": 1, "pan": 1, "ssn": 1})
        empty = sp.count_matches(text, classes=[])
        self.assertEqual(empty, {"counts": {}, "total": 0, "strong_counts": {}, "strong_total": 0})

    def test_registry_rejects_duplicates_and_bad_metadata(self):
        spec = sp.get_recognizer("email")
        with self.assertRaises(TypeError):
            sp.register_recognizer(None)
        # Constructing a duplicate recognizer id must fail; no global mutation.
        from saferouter_pii.registry import RecognizerSpec
        import re

        dup = RecognizerSpec(
            id="email", entity_type="X", category="contact", region="GLOBAL",
            countries=(), sensitivity="low", description="dup", regex=re.compile("x"),
            placeholder="<X>", priority=1,
        )
        with self.assertRaises(ValueError):
            sp.register_recognizer(dup)
        self.assertEqual(len(sp.get_recognizers()), 53)
        self.assertTrue(spec["id"] == "email")


if __name__ == "__main__":
    unittest.main()
