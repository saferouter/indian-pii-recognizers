"""Extra coverage for benchmark full-detection parity helpers."""

import unittest

from bench.corpus import DOCS
from bench.run import (
    _normalise_js_matches,
    _utf16_offset_to_codepoint,
    python_detections,
    run,
)


class BenchmarkParityHelpersTest(unittest.TestCase):
    def test_utf16_offsets_convert_to_python_code_points(self):
        # Two astral code points are four UTF-16 code units / two code points.
        text = "🙂🚀 PAN ABCDE1234F"
        utf16_len = len(text.encode("utf-16-le")) // 2
        self.assertEqual(_utf16_offset_to_codepoint(text, 0), 0)
        self.assertEqual(_utf16_offset_to_codepoint(text, 2), 1)
        self.assertEqual(_utf16_offset_to_codepoint(text, 4), 2)
        self.assertEqual(_utf16_offset_to_codepoint(text, 8), 6)
        self.assertEqual(_utf16_offset_to_codepoint(text, utf16_len), len(text))
        with self.assertRaises(ValueError):
            _utf16_offset_to_codepoint(text, 1)  # splits a surrogate pair
        with self.assertRaises(ValueError):
            _utf16_offset_to_codepoint(text, -1)
        with self.assertRaises(ValueError):
            _utf16_offset_to_codepoint(text, utf16_len + 1)

    def test_js_matches_are_normalised_without_losing_metadata(self):
        text = "🙂🚀 PAN ABCDE1234F"
        match = {
            "class": "pan",
            "text": "ABCDE1234F",
            "start": 7,
            "end": 17,
            "strength": "strong",
            "validated": False,
            "entity_type": "IN_PAN",
            "category": "tax_business",
            "canonical": "ABCDE1234F",
            "placeholder": "<PAN>",
        }
        normalised = _normalise_js_matches(text, [match])
        self.assertEqual(normalised[0]["start"], 5)
        self.assertEqual(normalised[0]["end"], 15)
        self.assertEqual(normalised[0]["class"], "pan")
        self.assertEqual(normalised[0]["canonical"], "ABCDE1234F")
        self.assertEqual(normalised[0]["placeholder"], "<PAN>")


class BenchmarkFullParityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()

    def test_parity_compares_every_full_detection(self):
        parity = self.report["parity"]
        self.assertIsNotNone(parity, "node unavailable: parity must run in CI")
        self.assertEqual(parity["docs_compared"], len(DOCS))
        self.assertEqual(parity["matches_compared"], sum(len(python_detections(d["text"])) for d in DOCS))
        self.assertEqual(parity["diffs"], [])


if __name__ == "__main__":
    unittest.main()
