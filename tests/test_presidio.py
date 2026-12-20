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
resolves is expected behaviour, not drift.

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
            self.name = name
            self.patterns = patterns
            self.supported_language = supported_language
            self.context = context

        def analyze(self, text, nlp_artifacts=None, regex_flags=None):
            results = []
            for pattern in self.patterns:
                # Real Presidio accepts a string or a compiled pattern;
                # the integration passes REGEX[k].pattern (a string).
                regex = re.compile(pattern.regex) if isinstance(pattern.regex, str) else pattern.regex
                for match in regex.finditer(text):
                    results.append(RecognizerResult(
                        match.start(), match.end(), pattern.score, self.supported_entity))
            return results

    presidio.Pattern = Pattern
    presidio.PatternRecognizer = PatternRecognizer
    presidio.RecognizerResult = RecognizerResult
    sys.modules["presidio_analyzer"] = presidio


try:
    import presidio_analyzer  # noqa: F401
    USING_REAL_PRESIDIO = True
except ImportError:
    _install_stub_presidio()
    USING_REAL_PRESIDIO = False

from indian_pii.presidio import build_recognizers  # noqa: E402


class PresidioConformanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recognizers = {r.name.split()[-2].lower(): r for r in build_recognizers()}

    def _found(self, klass, text):
        """Classes the recognizer accepts, validating like the engine does."""
        recognizer = self.recognizers[klass]
        found = []
        for result in recognizer.analyze(text):
            # The engine only keeps a result whose pattern text validates;
            # the pattern text comes from the normalised copy.
            if recognizer.validate_result(normalize_digits(text[result.start:result.end])):
                found.append(result)
        return found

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

    def test_normalize_digits_is_shared(self):
        # Both integration paths use the one shared module.
        detect_mod = importlib.import_module("indian_pii.detect")
        presidio_mod = importlib.import_module("indian_pii.presidio")
        normalization = importlib.import_module("indian_pii.normalization")
        self.assertIs(detect_mod.normalize_digits, normalization.normalize_digits)
        self.assertIs(presidio_mod.normalize_digits, normalization.normalize_digits)


if __name__ == "__main__":
    unittest.main()
