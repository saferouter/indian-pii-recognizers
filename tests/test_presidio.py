"""Cross-integration conformance: the Presidio path vs ``detect``.

The optional Presidio recognizers used to apply the raw patterns — no
numeral normalisation, so Devanagari-digit input they must find was
invisible to them while ``detect()`` found it (1c-7). These tests pin the
no-miss contract: every class ``detect`` accepts on a shared vector must
also be found by its recognizer, and the normalisation-sensitive case
must agree on offsets with the caller's original text.

Presidio's raw patterns deliberately over-match (its engine layer adds
context and scores), so the reverse direction is not asserted: a
recognizer finding more shapes than ``detect``'s span-claiming priority
resolves is expected behaviour, not drift. The overlap behaviour itself
IS pinned (2026-12-20 review, P2-6): GSTIN/PAN, email/UPI, mobile/UPI
and Aadhaar/bank spell out exactly what each interface reports, and
every overlapping result's offsets must stay valid against the caller's
original text.

When presidio-analyzer is installed (CI runs a job with the
``[presidio]`` extra), the real classes are exercised. Without it, a
faithful contract stub stands in: it mirrors the two APIs the
integration depends on (``Pattern``/``PatternRecognizer.__init__`` and
``PatternRecognizer.analyze`` returning results with ``start``/``end``/
``entity_type``), so the *integration's own code* — the ``analyze``
override that normalises before matching — is what is under test either
way.
"""

import importlib
import json
import pathlib
import re
import sys
import types
import unittest

from indian_pii import detect
from indian_pii.normalization import normalize_digits

VECTORS = json.loads((pathlib.Path(__file__).parent.parent / "js" / "vectors.json").read_text())


def _install_stub_presidio():
    """A minimal stand-in for presidio_analyzer's pattern machinery."""
    presidio = types.ModuleType("presidio_analyzer")

    class Pattern:
        def __init__(self, name, regex, score):
            self.name = name
            self.regex = regex
            self.score = score

    class RecognizerResult:
        def __init__(self, start, end, score, entity_type):
            self.start = start
            self.end = end
            self.score = score
            self.entity_type = entity_type

    class PatternRecognizer:
        def __init__(self, supported_entity=None, name=None, patterns=None,
                     supported_language=None, context=None, global_regex_flags=None):
            self.supported_entity = supported_entity
            self.supported_entities = [supported_entity] if supported_entity else []
            self.name = name
            self.patterns = patterns
            self.supported_language = supported_language
            self.context = context

        def analyze(self, text, entities=None, nlp_artifacts=None, regex_flags=None):
            results = []
            for pattern in self.patterns:
                # Real Presidio accepts a string or a compiled pattern;
                # the integration passes REGEX[k].pattern (a string).
                regex = re.compile(pattern.regex) if isinstance(pattern.regex, str) else pattern.regex
                for match in regex.finditer(text):
                    results.append(RecognizerResult(
                        match.start(), match.end(), pattern.score,
                        self.supported_entities[0]))
            return results

    class RecognizerRegistry:
        def __init__(self, recognizers=None, global_regex_flags=None,
                     supported_languages=None):
            self.recognizers = list(recognizers) if recognizers else []
            self.supported_languages = supported_languages or ["en"]

        def add_recognizer(self, recognizer):
            self.recognizers.append(recognizer)

        def remove_recognizer(self, recognizer_name, language=None):
            if language is None:
                self.recognizers = [
                    rec for rec in self.recognizers
                    if getattr(rec, "name", None) != recognizer_name
                ]
            else:
                self.recognizers = [
                    rec for rec in self.recognizers
                    if getattr(rec, "name", None) != recognizer_name
                    or getattr(rec, "supported_language", None) != language
                ]

    presidio.Pattern = Pattern
    presidio.PatternRecognizer = PatternRecognizer
    presidio.RecognizerResult = RecognizerResult
    presidio.RecognizerRegistry = RecognizerRegistry
    sys.modules["presidio_analyzer"] = presidio


try:
    import presidio_analyzer  # noqa: F401
    USING_REAL_PRESIDIO = True
except ImportError:
    _install_stub_presidio()
    USING_REAL_PRESIDIO = False

from presidio_analyzer import RecognizerRegistry  # noqa: E402
from indian_pii.presidio import build_recognizers, register_recognizers  # noqa: E402


class PresidioConformanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recognizers = {r.name.split()[-2].lower(): r for r in build_recognizers()}

    def _found(self, klass, text, recognizers=None):
        """Classes the recognizer accepts, validating like the engine does."""
        recognizer = (recognizers or self.recognizers)[klass]
        found = []
        for result in recognizer.analyze(text):
            # The engine only keeps a result whose pattern text validates;
            # the pattern text comes from the normalised copy.
            if recognizer.validate_result(normalize_digits(text[result.start:result.end])):
                found.append(result)
        return found

    @staticmethod
    def _by_class(recognizers):
        return {r.name.split()[-2].lower(): r for r in recognizers}

    def test_no_class_detect_finds_is_missed(self):
        for vector in VECTORS:
            with self.subTest(vector["text"]):
                for klass in sorted({i.data_class for i in detect(vector["text"])}):
                    self.assertTrue(
                        self._found(klass, vector["text"]),
                        f"detect found {klass}; the recognizer must not miss it",
                    )

    def test_devanagari_aadhaar_offsets_align_with_original_text(self):
        # The normalisation-sensitive case: the recognizers scan an
        # ASCII-normalised copy, but reported offsets must stay valid
        # against the caller's ORIGINAL text.
        text = "aadhaar २३४५ ६७८९ ०१२४"
        d = detect(text)[0]
        results = self._found("aadhaar", text)
        self.assertTrue(results, "the Devanagari-digit Aadhaar must be found")
        r = results[0]
        self.assertEqual((r.start, r.end), (d.start, d.end), "offsets match detect")
        self.assertEqual(normalize_digits(text[r.start:r.end]), d.text,
                         "the caller's spelling normalises to detect's reported value")
        # The miss was in the regex layer: the ASCII-anchored shapes
        # ([2-9], \d{4} …) do not match Devanagari digits, so the raw
        # pattern finds nothing. The analyze() override is what makes the
        # recognizer see the normalised copy. Pin both halves so removing
        # the override fails this test.
        from indian_pii.patterns import REGEX
        self.assertIsNone(REGEX["aadhaar"].search(text),
                          "the raw pattern misses Devanagari digits: normalisation is the fix")

    def _both(self, klasses, text):
        """detect's resolution AND the recognizer's raw results, side by side.

        detect resolves overlaps by span-claiming priority (one winner);
        the Presidio layer has no such claiming — each class recognizer
        runs independently, so overlapping shapes surface as multiple
        results for the engine's context/scoring layer to resolve. These
        tests pin that divergence as deliberate (2026-12-20 review,
        P2-6): every result's offsets must stay valid against the
        caller's ORIGINAL text (text[start:end] normalises to a valid
        member of the class), even when the result overlaps another.
        """
        d = [(m.data_class, m.start, m.end, m.text) for m in detect(text)]
        return d, self._many(klasses, text)

    def _many(self, klasses, text):
        out = []
        for klass in klasses:
            for r in self._found(klass, text):
                out.append((klass, r.start, r.end))
        return out

    def test_gstin_never_yields_pan_on_either_interface(self):
        # A GSTIN embeds a PAN-shaped substring (AACR5055K in
        # 27AAACR5055K1Z7), but the PAN shape is \b-delimited and digits
        # sit on both sides — no boundary, no PAN match anywhere. detect
        # resolves to gstin; the Presidio layer agrees: exactly one class.
        # (If a pattern change makes PAN surface inside a GSTIN, this pin
        # forces the change to be conscious.)
        text = "GSTIN 27AAACR5055K1Z7"
        d, raw = self._both(["gstin", "pan"], text)
        self.assertEqual([c for c, *_ in d], ["gstin"])
        self.assertEqual([c for c, *_ in raw], ["gstin"], "PAN must not surface inside a GSTIN")
        # One GSTIN result, and its slice IS the detect-reported value.
        (klass, start, end), = [r for r in raw]
        self.assertEqual((start, end), (d[0][1], d[0][2]))
        self.assertEqual(text[start:end], d[0][3])

    def test_email_and_upi_overlap_as_two_results(self):
        # "alice@bank.co.in" is both an email (whole span) and a
        # UPI-shaped VPA ("alice@bank", the local part plus a bank
        # handle). detect claims the email span and drops the rest;
        # the Presidio layer reports BOTH — overlapping, by design.
        text = "write to alice@bank.co.in"
        d, raw = self._both(["email", "upi"], text)
        self.assertEqual([c for c, *_ in d], ["email"])
        self.assertEqual(sorted(raw), [("email", 9, 25), ("upi", 9, 19)])
        for _, start, end in raw:
            slice_ = text[start:end]
            self.assertIn("@", slice_, "the slice is still an identifier shape")
            self.assertTrue(slice_[-1].isalnum(), f"slice {slice_!r} valid against the original text")

    def test_upi_vpa_also_surfaces_its_mobile_prefix(self):
        # "9876543210@ybl": the VPA's local part is a valid mobile
        # number. detect claims upi; the Presidio layer reports upi AND
        # mobile, and the mobile result sits strictly inside the upi one.
        text = "my upi is 9876543210@ybl"
        d, raw = self._both(["upi", "mobile"], text)
        self.assertEqual([c for c, *_ in d], ["upi"])
        self.assertEqual(sorted(raw), [("mobile", 10, 20), ("upi", 10, 24)])
        self.assertEqual(text[10:20], "9876543210", "the mobile slice is the VPA's local part")

    def test_aadhaar_and_bank_report_the_same_span_twice(self):
        # A 12-digit Aadhaar is also shape-valid as a bank account
        # (8-19 digits, no keyword required). detect's priority claims
        # aadhaar; the Presidio layer reports BOTH classes at the SAME
        # offsets — the engine's context layer decides which label wins.
        text = "aadhaar 234567890124 in bank a/c 234567890124"
        d, raw = self._both(["aadhaar", "bank"], text)
        self.assertEqual([c for c, *_ in d], ["aadhaar", "aadhaar"])
        self.assertEqual(sorted(raw), [
            ("aadhaar", 8, 20), ("aadhaar", 33, 45),
            ("bank", 8, 20), ("bank", 33, 45),
        ], "both classes surface at identical spans; claiming is the engine's job")

    def test_overlapping_results_stay_valid_on_devanagari_input(self):
        # The overlap cases on Indic numerals: the recognizers scan the
        # normalised copy, so their offsets must still slice the caller's
        # ORIGINAL text into a shape that normalises back to the value
        # detect reported — for every overlapping result.
        text = "aadhaar २३४५ ६७८९ ०१२४"
        d, raw = self._both(["aadhaar", "bank"], text)
        self.assertTrue(d, "detect finds the Devanagari Aadhaar")
        self.assertIn(("aadhaar", 8, 22), raw)
        self.assertIn(("bank", 8, 22), raw, "the bank shape normalises out of the same digits too")
        for _, start, end in raw:
            self.assertEqual(normalize_digits(text[start:end]), d[0][3],
                             "each result's slice normalises to detect's value")

    def test_normalize_digits_is_shared(self):
        # Both integration paths use the one shared module.
        detect_mod = importlib.import_module("indian_pii.detect")
        presidio_mod = importlib.import_module("indian_pii.presidio")
        normalization = importlib.import_module("indian_pii.normalization")
        self.assertIs(detect_mod.normalize_digits, normalization.normalize_digits)
        self.assertIs(presidio_mod.normalize_digits, normalization.normalize_digits)

    def test_context_required_new_classes_are_gated_in_presidio(self):
        # The raw DIN/PIN patterns are shape-only; they must not become
        # Presidio findings without nearby context, mirroring detect().
        self.assertTrue(self._found("din", "DIN 01234567"))
        self.assertEqual(self._found("din", "01234567"), [])
        self.assertTrue(self._found("pincode", "PIN code 411001"))
        self.assertEqual(self._found("pincode", "411001"), [])

    def test_new_structural_validators_are_applied_in_presidio(self):
        self.assertTrue(self._found("driving_licence", "Driving Licence MH1420110012345"))
        self.assertEqual(self._found("driving_licence", "Driving Licence MH1499110012345"), [])
        self.assertTrue(self._found("cin", "CIN U74999DL2015PTC123456"))
        self.assertEqual(self._found("cin", "CIN U74999ZZ2015PTC123456"), [])


def _fake_builtin(class_name, entities, language="en", builtin=True):
    module = (
        "presidio_analyzer.predefined_recognizers.fake"
        if builtin else "tests.custom_recognizer"
    )
    cls = type(class_name, (), {"__module__": module})
    recognizer = cls()
    recognizer.name = class_name
    recognizer.supported_entities = list(entities)
    recognizer.supported_entity = entities[0] if entities else None
    recognizer.supported_language = language
    return recognizer


class PresidioConfigurationTest(unittest.TestCase):
    _by_class = staticmethod(PresidioConformanceTest._by_class)
    _found = PresidioConformanceTest._found

    def setUp(self):
        self.recognizers = self._by_class(build_recognizers())

    def test_enable_disable_classes(self):
        selected = build_recognizers(classes=["pan", "email", "aadhaar"])
        self.assertEqual(
            [r.name.split()[-2].lower() for r in selected],
            ["email", "aadhaar", "pan"],
            "selection preserves priority order",
        )
        self.assertEqual(build_recognizers(classes=[]), [])
        excluded = build_recognizers(
            classes=(name for name in ["pan", "aadhaar"]),
            exclude=["aadhaar"],
        )
        self.assertEqual(
            [r.name.split()[-2].lower() for r in excluded], ["pan"]
        )
        with self.assertRaises(ValueError):
            build_recognizers(classes=["not-a-class"])
        with self.assertRaises(ValueError):
            build_recognizers(exclude=["not-a-class"])
        with self.assertRaises(TypeError):
            build_recognizers(classes="pan")
        with self.assertRaises(TypeError):
            build_recognizers(exclude="pan")

    def test_custom_context_keywords_are_per_call(self):
        default = self._by_class(build_recognizers())
        custom = self._by_class(
            build_recognizers(
                context_keywords={
                    "pincode": ["zip", "postal code"],
                    "pan": ("tax id",),
                }
            )
        )
        self.assertIn("pin", default["pincode"].context)
        self.assertEqual(custom["pincode"].context, ["zip", "postal code"])
        self.assertEqual(custom["pan"].context, ["tax id"])

        # Context-required gating uses the custom keywords for this call.
        self.assertTrue(self._found("pincode", "zip 411001", custom))
        self.assertEqual(self._found("pincode", "PIN 411001", custom), [])
        # The shared defaults are unchanged for other calls and detect().
        self.assertTrue(self._found("pincode", "PIN 411001"))
        disabled = self._by_class(
            build_recognizers(context_keywords={"pincode": []})
        )
        self.assertEqual(disabled["pincode"].context, [])
        self.assertEqual(self._found("pincode", "PIN 411001", disabled), [])
        from indian_pii.recognizers import has_context
        self.assertTrue(has_context("pincode", "PIN 411001"))
        self.assertFalse(has_context("pincode", "PIN 411001", ("zip",)))
        self.assertTrue(has_context("pincode", "zip 411001", ("zip",)))

        with self.assertRaises(ValueError):
            build_recognizers(context_keywords={"not-a-class": ["x"]})
        with self.assertRaises(TypeError):
            build_recognizers(context_keywords={"pan": "tax"})
        with self.assertRaises(TypeError):
            build_recognizers(context_keywords={"pan": [1]})
        with self.assertRaises(ValueError):
            build_recognizers(context_keywords={"pan": ["   "]})

    def test_entity_mapping_defaults_and_overrides(self):
        from indian_pii.taxonomy import ENTITY_TYPES

        default = self._by_class(build_recognizers(classes=["pan", "mobile"]))
        for klass, recognizer in default.items():
            self.assertEqual(
                recognizer.supported_entities, [ENTITY_TYPES[klass]]
            )
            self.assertEqual(recognizer.entity_type, ENTITY_TYPES[klass])
        self.assertTrue(self._found("pan", "PAN ABCDE1234F", default)[0].entity_type == "IN_PAN")

        custom = self._by_class(
            build_recognizers(
                classes=["pan", "mobile"],
                entity_map={"pan": "TAX_ID", "mobile": "PHONE_NUMBER"},
            )
        )
        self.assertEqual(custom["pan"].supported_entities, ["TAX_ID"])
        self.assertEqual(custom["mobile"].supported_entities, ["PHONE_NUMBER"])
        results = self._found("pan", "PAN ABCDE1234F", custom)
        self.assertEqual([r.entity_type for r in results], ["TAX_ID"])

        self.assertTrue(default["pan"].checksum_validated is False)
        self.assertTrue(
            self._by_class(build_recognizers(classes=["aadhaar"]))["aadhaar"].checksum_validated
        )
        self.assertTrue(
            self._by_class(build_recognizers(classes=["pincode"]))["pincode"].context_required
        )

        with self.assertRaises(ValueError):
            build_recognizers(entity_map={"not-a-class": "X"})
        with self.assertRaises(TypeError):
            build_recognizers(entity_map={"pan": 1})
        with self.assertRaises(ValueError):
            build_recognizers(entity_map={"pan": "   "})

    def test_analyze_accepts_engine_style_entities_argument(self):
        recognizer = self._by_class(build_recognizers(classes=["pan"]))["pan"]
        results = recognizer.analyze("PAN ABCDE1234F", ["IN_PAN"])
        self.assertTrue(results)
        self.assertEqual(results[0].entity_type, "IN_PAN")

    def test_register_recognizers_adds_without_touching_registry_by_default(self):
        email = _fake_builtin("EmailRecognizer", ["EMAIL_ADDRESS"])
        pan = _fake_builtin("InPanRecognizer", ["IN_PAN"])
        registry = RecognizerRegistry(recognizers=[email, pan])
        added = register_recognizers(registry, classes=["email", "pan"])
        self.assertEqual(
            [r.name.split()[-2].lower() for r in added], ["email", "pan"]
        )
        self.assertEqual(len(registry.recognizers), 4)
        self.assertIn(email, registry.recognizers)
        self.assertIn(pan, registry.recognizers)
        self.assertIn(added[0], registry.recognizers)
        self.assertIn(added[1], registry.recognizers)

    def test_suppress_builtin_overlaps_only_removes_overlapping_builtins(self):
        builtins = [
            _fake_builtin("EmailRecognizer", ["EMAIL_ADDRESS"]),
            _fake_builtin("CreditCardRecognizer", ["CREDIT_CARD"]),
            _fake_builtin("PhoneRecognizer", ["PHONE_NUMBER"]),
            _fake_builtin("IbanRecognizer", ["IBAN_CODE"]),
            _fake_builtin("InAadhaarRecognizer", ["IN_AADHAAR"]),
            _fake_builtin("InGstinRecognizer", ["IN_GSTIN"]),
            _fake_builtin("InPanRecognizer", ["IN_PAN"]),
            _fake_builtin("InPassportRecognizer", ["IN_PASSPORT"]),
            _fake_builtin("InVoterRecognizer", ["IN_VOTER"]),
        ]
        date = _fake_builtin("DateRecognizer", ["DATE_TIME"])
        custom_email = _fake_builtin(
            "CustomEmailRecognizer", ["EMAIL_ADDRESS"], builtin=False
        )
        other_language_email = _fake_builtin(
            "EmailRecognizer", ["EMAIL_ADDRESS"], language="hi"
        )
        registry = RecognizerRegistry(
            recognizers=builtins + [date, custom_email, other_language_email]
        )
        selected = [
            "email", "creditcard", "aadhaar", "gstin", "pan",
            "mobile91", "ifsc", "passport", "voter_id",
        ]
        added = register_recognizers(
            registry,
            classes=selected,
            suppress_builtin_overlaps=True,
        )
        self.assertEqual(len(added), len(selected))
        for removed in builtins:
            self.assertNotIn(removed, registry.recognizers)
        self.assertIn(date, registry.recognizers)
        self.assertIn(custom_email, registry.recognizers)
        self.assertIn(other_language_email, registry.recognizers)
        for recognizer in added:
            self.assertIn(recognizer, registry.recognizers)

    def test_suppress_builtin_overlaps_is_scoped_to_selected_classes(self):
        email = _fake_builtin("EmailRecognizer", ["EMAIL_ADDRESS"])
        in_pan = _fake_builtin("InPanRecognizer", ["IN_PAN"])
        registry = RecognizerRegistry(recognizers=[email, in_pan])
        added = register_recognizers(
            registry,
            classes=["pan"],
            entity_map={"pan": "TAX_ID"},
            suppress_builtin_overlaps=True,
        )
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0].supported_entities, ["TAX_ID"])
        self.assertIn(email, registry.recognizers, "unrelated built-in retained")
        self.assertNotIn(in_pan, registry.recognizers, "overlapping built-in removed")


if __name__ == "__main__":
    unittest.main()
