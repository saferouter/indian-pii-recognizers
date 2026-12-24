"""Real Presidio integration tests.

These tests exercise the recognised flow end to end with the actual
``presidio_analyzer`` and ``presidio_anonymizer`` packages: the
``AnalyzerEngine``, a real ``RecognizerRegistry`` and the
``AnonymizerEngine``.  They are skipped when the optional Presidio extra
is not installed, so the core suite stays dependency-free; the dedicated
Presidio CI job installs the extra and runs them for real.
"""

import json
import pathlib
import unittest

from indian_pii import (
    PLACEHOLDERS,
    canonicalize,
    detect,
)
from indian_pii.normalization import normalize_digits
from indian_pii.presidio import (
    RESULT_METADATA_KEY,
    build_recognizers,
    get_match_metadata,
    register_recognizers,
)
from indian_pii.taxonomy import ENTITY_TYPES

VECTORS = json.loads(
    (pathlib.Path(__file__).parent.parent / "js" / "vectors.json").read_text()
)


def _load_presidio():
    try:
        import presidio_analyzer
        from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
        from presidio_analyzer.nlp_engine import NoOpNlpEngine
    except ImportError:
        return False, None, None, None, None
    if getattr(presidio_analyzer, "_indian_pii_stub", False):
        # tests.test_presidio installs a contract stub when the real
        # package is missing; never mistake that for the real library.
        return False, None, None, None, None
    return True, AnalyzerEngine, RecognizerRegistry, NoOpNlpEngine, presidio_analyzer


(
    HAVE_ANALYZER,
    AnalyzerEngine,
    RecognizerRegistry,
    NoOpNlpEngine,
    presidio_analyzer,
) = _load_presidio()

HAVE_ANONYMIZER = False
AnonymizerEngine = None
OperatorConfig = None
if HAVE_ANALYZER:
    try:
        from presidio_anonymizer import AnonymizerEngine
        from presidio_anonymizer.entities import OperatorConfig
    except ImportError:
        AnonymizerEngine = None
        OperatorConfig = None
    else:
        HAVE_ANONYMIZER = True


def make_analyzer(**build_kwargs):
    registry = RecognizerRegistry(
        recognizers=build_recognizers(**build_kwargs),
        supported_languages=["en"],
    )
    return AnalyzerEngine(
        registry=registry,
        nlp_engine=NoOpNlpEngine([{"lang_code": "en", "model_name": "noop"}]),
        supported_languages=["en"],
    )


def sorted_by_span(results):
    return sorted(results, key=lambda result: (result.start, result.end, result.entity_type))


@unittest.skipUnless(HAVE_ANALYZER, "presidio-analyzer is not installed")
class RealAnalyzerEngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = make_analyzer()

    def test_all_shared_vectors_match_core_detection_and_metadata(self):
        for vector in VECTORS:
            with self.subTest(vector["text"]):
                text = vector["text"]
                expected = sorted(detect(text), key=lambda ident: ident.start)
                actual = sorted_by_span(
                    self.engine.analyze(text=text, language="en")
                )

                self.assertEqual(
                    len(actual), len(expected),
                    "the engine must report exactly what core detect claims",
                )
                for result, ident in zip(actual, expected):
                    self.assertEqual((result.start, result.end), (ident.start, ident.end))
                    self.assertEqual(result.entity_type, ident.entity_type)
                    self.assertEqual(
                        normalize_digits(text[result.start:result.end]),
                        ident.text,
                        "offsets address the caller's original string",
                    )
                    meta = get_match_metadata(result)
                    self.assertIsNotNone(meta)
                    self.assertEqual(meta.data_class, ident.data_class)
                    self.assertEqual(meta.entity_type, ident.entity_type)
                    self.assertEqual(meta.presidio_entity_type, result.entity_type)
                    self.assertEqual(meta.category, ident.category)
                    self.assertEqual(meta.strength, ident.strength)
                    self.assertEqual(meta.validated, ident.validated)
                    self.assertEqual(meta.checksum_validated, ident.validated)
                    self.assertEqual(
                        meta.canonical,
                        canonicalize(ident.data_class, ident.text),
                    )
                    self.assertEqual(meta.placeholder, PLACEHOLDERS[ident.data_class])
                    # Scores reflect core strength, not checksum validation:
                    # a checksum-validated Aadhaar and a structural PAN both
                    # get the configured strong score; weak matches get
                    # half of it.
                    expected_score = 0.5 if ident.strength == "strong" else 0.25
                    self.assertEqual(result.score, expected_score)
                    self.assertNotEqual(result.score, 1.0)
                    raw = result.recognition_metadata[RESULT_METADATA_KEY]
                    self.assertEqual(raw["data_class"], ident.data_class)
                    self.assertEqual(raw["category"], ident.category)
                    self.assertEqual(raw["strength"], ident.strength)
                    self.assertEqual(raw["validated"], ident.validated)
                    self.assertEqual(raw["canonical"], meta.canonical)
                    self.assertIn(
                        presidio_analyzer.RecognizerResult.RECOGNIZER_IDENTIFIER_KEY,
                        result.recognition_metadata,
                        "AnalyzerEngine metadata survives the analysis pipeline",
                    )

    def test_entity_taxonomy_defaults_cover_every_class(self):
        engine_types = set(self.engine.get_supported_entities(language="en"))
        self.assertEqual(engine_types, set(ENTITY_TYPES.values()))

    def test_selection_exclusion_and_engine_entity_filter(self):
        text = "write to alice@bank.co.in"
        email_only = make_analyzer(classes=["email", "upi"])
        results = sorted_by_span(email_only.analyze(text=text, language="en"))
        self.assertEqual(
            [(r.entity_type, r.start, r.end) for r in results],
            [("IN_EMAIL", 9, 25)],
        )

        upi_only = make_analyzer(classes=["upi"])
        results = sorted_by_span(upi_only.analyze(text=text, language="en"))
        self.assertEqual(
            [(r.entity_type, r.start, r.end) for r in results],
            [("IN_UPI", 9, 19)],
        )

        excluded_email = make_analyzer(classes=["email", "upi"], exclude=["email"])
        results = sorted_by_span(excluded_email.analyze(text=text, language="en"))
        self.assertEqual(
            [(r.entity_type, r.start, r.end) for r in results],
            [("IN_UPI", 9, 19)],
            "excluding email lets the selected UPI recognizer claim the span",
        )

        # Excluding a higher-priority class also changes claiming for a
        # shared numeric shape, exactly as core detect(classes=...) does.
        bank_only = make_analyzer(classes=["aadhaar", "bank"], exclude=["aadhaar"])
        text = "aadhaar 234567890124"
        results = sorted_by_span(bank_only.analyze(text=text, language="en"))
        self.assertEqual(
            [(r.entity_type, r.start, r.end) for r in results],
            [("IN_BANK", 8, 20)],
        )

        # Presidio's per-call entities filter selects recognizers.
        text = "PAN ABCDE1234F and aadhaar 2345 6789 0124"
        results = self.engine.analyze(
            text=text, language="en", entities=["IN_PAN"]
        )
        self.assertEqual([r.entity_type for r in results], ["IN_PAN"])

    def test_overlap_resolution_matches_core(self):
        cases = [
            ("GSTIN 27AAACR5055K1Z7", ["IN_GSTIN"]),
            ("write to alice@bank.co.in", ["IN_EMAIL"]),
            ("my upi is 9876543210@ybl", ["IN_UPI"]),
            (
                "aadhaar 234567890124 in bank a/c 234567890124",
                ["IN_AADHAAR", "IN_AADHAAR"],
            ),
            ("call +91 98765 43210", ["IN_MOBILE91"]),
            ("card 4111 1111 1111 1111", ["IN_CREDITCARD"]),
        ]
        for text, expected_types in cases:
            with self.subTest(text):
                results = sorted_by_span(
                    self.engine.analyze(text=text, language="en")
                )
                self.assertEqual([r.entity_type for r in results], expected_types)
                spans = [(r.start, r.end) for r in results]
                for (_, previous_end), (next_start, _) in zip(spans, spans[1:]):
                    self.assertLessEqual(
                        previous_end, next_start,
                        "claimed spans never overlap",
                    )
                self.assertEqual(
                    sorted((i.data_class, i.start, i.end) for i in detect(text)),
                    sorted(
                        (
                            get_match_metadata(r).data_class,
                            r.start,
                            r.end,
                        )
                        for r in results
                    ),
                )

    def test_context_gating_weak_scores_and_checksum_fields(self):
        engine = make_analyzer(
            classes=[
                "pan", "aadhaar", "gstin", "creditcard", "din", "pincode"
            ],
        )
        # Context-required shapes do not leak without surrounding keywords.
        self.assertEqual(
            engine.analyze(text="01234567", language="en", entities=["IN_DIN"]),
            [],
        )
        self.assertEqual(
            engine.analyze(text="411001", language="en", entities=["IN_PINCODE"]),
            [],
        )
        din = engine.analyze(
            text="DIN 01234567", language="en", entities=["IN_DIN"]
        )
        self.assertEqual([r.entity_type for r in din], ["IN_DIN"])
        pincode = engine.analyze(
            text="PIN code 411001", language="en", entities=["IN_PINCODE"]
        )
        self.assertEqual([r.entity_type for r in pincode], ["IN_PINCODE"])

        weak_pan = engine.analyze(
            text="ABCDE1234F", language="en", entities=["IN_PAN"]
        )
        strong_pan = engine.analyze(
            text="PAN ABCDE1234F", language="en", entities=["IN_PAN"]
        )
        self.assertEqual(weak_pan[0].score, 0.25)
        self.assertEqual(strong_pan[0].score, 0.5)
        self.assertEqual(get_match_metadata(weak_pan[0]).strength, "weak")
        self.assertEqual(get_match_metadata(strong_pan[0]).strength, "strong")
        self.assertFalse(get_match_metadata(weak_pan[0]).validated)

        aadhaar = engine.analyze(
            text="aadhaar 2345 6789 0124",
            language="en",
            entities=["IN_AADHAAR"],
        )[0]
        gstin = engine.analyze(
            text="GSTIN 27AAACR5055K1Z7",
            language="en",
            entities=["IN_GSTIN"],
        )[0]
        card = engine.analyze(
            text="card 4111 1111 1111 1111",
            language="en",
            entities=["IN_CREDITCARD"],
        )[0]
        for result in (aadhaar, gstin, card):
            self.assertEqual(result.score, 0.5)
            self.assertTrue(get_match_metadata(result).validated)
            self.assertTrue(get_match_metadata(result).checksum_validated)
        # Invalid checksums are rejected before they reach the engine.
        self.assertEqual(
            engine.analyze(
                text="aadhaar 2345 6789 0125",
                language="en",
                entities=["IN_AADHAAR"],
            ),
            [],
        )
        self.assertEqual(
            engine.analyze(
                text="card 4111 1111 1111 1112",
                language="en",
                entities=["IN_CREDITCARD"],
            ),
            [],
        )

        custom = make_analyzer(classes=["pan"], score=0.8, weak_score=0.15)
        self.assertEqual(
            custom.analyze(text="ABCDE1234F", language="en")[0].score, 0.15
        )
        self.assertEqual(
            custom.analyze(text="PAN ABCDE1234F", language="en")[0].score, 0.8
        )

    def test_custom_context_keywords_and_entity_map(self):
        engine = make_analyzer(
            classes=["pincode", "pan"],
            context_keywords={"pincode": ["zip"], "pan": ["tax id"]},
            entity_map={"pan": "TAX_ID"},
        )
        self.assertEqual(
            engine.analyze(
                text="PIN 411001", language="en", entities=["IN_PINCODE"]
            ),
            [],
        )
        zipped = engine.analyze(
            text="zip 411001", language="en", entities=["IN_PINCODE"]
        )
        self.assertEqual([r.entity_type for r in zipped], ["IN_PINCODE"])

        mapped = engine.analyze(
            text="tax id ABCDE1234F", language="en", entities=["TAX_ID"]
        )
        self.assertEqual([r.entity_type for r in mapped], ["TAX_ID"])
        meta = get_match_metadata(mapped[0])
        self.assertEqual(meta.entity_type, "IN_PAN")
        self.assertEqual(meta.presidio_entity_type, "TAX_ID")
        self.assertEqual(meta.strength, "strong")

        weak = engine.analyze(
            text="ABCDE1234F", language="en", entities=["TAX_ID"]
        )
        self.assertEqual(get_match_metadata(weak[0]).strength, "weak")

        # The shared default context is unchanged for the default engine.
        default = self.engine.analyze(
            text="PIN 411001", language="en", entities=["IN_PINCODE"]
        )
        self.assertEqual([r.entity_type for r in default], ["IN_PINCODE"])

    def test_unicode_digits_offsets_and_multi_identifier_document(self):
        text = (
            "🙂 PAN ABCDE1234F, Aadhaar २३४५ ६७८९ ०१२४, "
            "card ４１１１ １１１１ １１１１ １１１１, "
            "email rajesh@example.com, phone +91 98765 43210, "
            "IFSC HDFC0001234, PIN code 411001."
        )
        expected = sorted(detect(text), key=lambda ident: ident.start)
        actual = sorted_by_span(self.engine.analyze(text=text, language="en"))
        self.assertEqual(len(actual), len(expected))
        self.assertEqual(
            {r.entity_type for r in actual},
            {
                "IN_PAN",
                "IN_AADHAAR",
                "IN_CREDITCARD",
                "IN_EMAIL",
                "IN_MOBILE91",
                "IN_IFSC",
                "IN_PINCODE",
            },
        )
        self.assertIn("🙂", text[: actual[0].start], "offsets are Python code points")
        for result, ident in zip(actual, expected):
            self.assertEqual((result.start, result.end), (ident.start, ident.end))
            self.assertEqual(
                normalize_digits(text[result.start:result.end]), ident.text
            )
            meta = get_match_metadata(result)
            self.assertEqual(meta.data_class, ident.data_class)
            self.assertEqual(meta.canonical, canonicalize(ident.data_class, ident.text))
            if ident.data_class in ("aadhaar", "creditcard"):
                self.assertTrue(meta.checksum_validated)
                self.assertEqual(meta.canonical, ident.text.replace(" ", ""))

    def test_decision_process_and_metadata_survive_engine(self):
        text = "aadhaar 2345 6789 0124 PAN ABCDE1234F"
        results = self.engine.analyze(
            text=text,
            language="en",
            return_decision_process=True,
        )
        by_type = {r.entity_type: r for r in results}
        aadhaar = by_type["IN_AADHAAR"]
        pan = by_type["IN_PAN"]
        self.assertTrue(get_match_metadata(aadhaar).validated)
        self.assertFalse(get_match_metadata(pan).validated)
        self.assertEqual(aadhaar.analysis_explanation.validation_result, True)
        self.assertIsNone(pan.analysis_explanation.validation_result)
        self.assertIn(
            "strength=strong", aadhaar.analysis_explanation.textual_explanation
        )

        without_process = self.engine.analyze(text=text, language="en")
        self.assertTrue(all(r.analysis_explanation is None for r in without_process))
        self.assertTrue(
            all(get_match_metadata(r) is not None for r in without_process)
        )

    def test_register_recognizers_and_suppress_real_builtins(self):
        from presidio_analyzer import Pattern, PatternRecognizer
        from presidio_analyzer.predefined_recognizers import (
            CreditCardRecognizer,
            EmailRecognizer,
            InAadhaarRecognizer,
            InPanRecognizer,
        )

        builtins = [
            EmailRecognizer(),
            CreditCardRecognizer(),
            InAadhaarRecognizer(),
            InPanRecognizer(),
        ]
        custom = PatternRecognizer(
            supported_entity="CUSTOM_ID",
            name="CustomIdRecognizer",
            patterns=[Pattern("custom", r"CUSTOM-[0-9]{4}", 0.5)],
        )
        registry = RecognizerRegistry(
            recognizers=builtins + [custom],
            supported_languages=["en"],
        )
        added = register_recognizers(
            registry,
            classes=["email", "creditcard", "aadhaar", "pan"],
            suppress_builtin_overlaps=True,
        )
        self.assertEqual(len(added), 4)
        for recognizer in builtins:
            self.assertNotIn(recognizer, registry.recognizers)
        self.assertIn(custom, registry.recognizers)

        engine = AnalyzerEngine(
            registry=registry,
            nlp_engine=NoOpNlpEngine([{"lang_code": "en", "model_name": "noop"}]),
            supported_languages=["en"],
        )
        text = (
            "email rajesh@example.com card 4111 1111 1111 1111 "
            "aadhaar 2345 6789 0124 PAN ABCDE1234F CUSTOM-1234"
        )
        results = sorted_by_span(engine.analyze(text=text, language="en"))
        self.assertEqual(
            [r.entity_type for r in results],
            [
                "IN_EMAIL",
                "IN_CREDITCARD",
                "IN_AADHAAR",
                "IN_PAN",
                "CUSTOM_ID",
            ],
        )

        # Without suppression, the existing built-ins are left untouched.
        registry2 = RecognizerRegistry(
            recognizers=[EmailRecognizer(), InPanRecognizer()],
            supported_languages=["en"],
        )
        register_recognizers(registry2, classes=["email", "pan"])
        self.assertEqual(len(registry2.recognizers), 4)


@unittest.skipUnless(
    HAVE_ANALYZER and HAVE_ANONYMIZER,
    "presidio-analyzer/presidio-anonymizer are not installed",
)
class RealAnonymizerEngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analyzer = make_analyzer(
            classes=["pan", "aadhaar", "email", "mobile91", "bank"]
        )

    def test_default_replace_and_operator_configurations(self):
        text = (
            "PAN ABCDE1234F, Aadhaar 2345 6789 0124, "
            "mail rajesh@example.com, phone +91 98765 43210."
        )
        results = self.analyzer.analyze(text=text, language="en")
        anonymizer = AnonymizerEngine()
        anonymized = anonymizer.anonymize(text=text, analyzer_results=results)
        self.assertEqual(
            anonymized.text,
            "PAN <IN_PAN>, Aadhaar <IN_AADHAAR>, "
            "mail <IN_EMAIL>, phone <IN_MOBILE91>.",
        )

        configured = anonymizer.anonymize(
            text=text,
            analyzer_results=results,
            operators={
                "IN_PAN": OperatorConfig("replace", {"new_value": "[PAN]"}),
                "IN_AADHAAR": OperatorConfig(
                    "mask",
                    {
                        "chars_to_mask": 4,
                        "masking_char": "*",
                        "from_end": True,
                    },
                ),
                "IN_EMAIL": OperatorConfig("redact", {}),
            },
        )
        self.assertEqual(
            configured.text,
            "PAN [PAN], Aadhaar 2345 6789 ****, mail , "
            "phone <IN_MOBILE91>.",
        )

    def test_overlap_resolution_makes_default_anonymization_unambiguous(self):
        # Aadhaar and bank both shape-match these digits. Because the
        # analyzer suppresses the lower-priority bank result, the
        # anonymizer never has to pick between two labels for one span.
        text = "aadhaar 234567890124 in bank a/c 234567890124"
        results = sorted_by_span(self.analyzer.analyze(text=text, language="en"))
        self.assertEqual(
            [(r.entity_type, r.start, r.end) for r in results],
            [("IN_AADHAAR", 8, 20), ("IN_AADHAAR", 33, 45)],
        )
        anonymized = AnonymizerEngine().anonymize(
            text=text, analyzer_results=results
        )
        self.assertEqual(
            anonymized.text, "aadhaar <IN_AADHAAR> in bank a/c <IN_AADHAAR>"
        )
        self.assertNotIn("IN_BANK", anonymized.text)

    def test_anonymizing_multi_identifier_document_keeps_other_text(self):
        text = (
            "KYC: PAN ABCDE1234F, UPI rajesh@okhdfcbank, "
            "card 4111 1111 1111 1111, PIN code 411001."
        )
        analyzer = make_analyzer(
            classes=["pan", "upi", "creditcard", "pincode"]
        )
        results = sorted_by_span(analyzer.analyze(text=text, language="en"))
        self.assertEqual(
            [r.entity_type for r in results],
            ["IN_PAN", "IN_UPI", "IN_CREDITCARD", "IN_PINCODE"],
        )
        anonymized = AnonymizerEngine().anonymize(
            text=text, analyzer_results=results
        )
        self.assertEqual(
            anonymized.text,
            "KYC: PAN <IN_PAN>, UPI <IN_UPI>, "
            "card <IN_CREDITCARD>, PIN code <IN_PINCODE>.",
        )
        for result in results:
            self.assertNotIn(text[result.start:result.end], anonymized.text)


if __name__ == "__main__":
    unittest.main()
