import json
import pathlib
import unittest

from indian_pii import PLACEHOLDERS, canonicalize, detect, redact
from indian_pii.normalization import normalize_digits

VECTORS = json.loads((pathlib.Path(__file__).parent.parent / "js" / "vectors.json").read_text())

MATCH_FIELDS = {
    "class",
    "text",
    "start",
    "end",
    "strength",
    "validated",
    "entity_type",
    "category",
    "canonical",
    "placeholder",
}


def _expected_redaction(text, matches, replacement):
    out = []
    last = 0
    for match in matches:
        out.append(text[last:match["start"]])
        out.append(replacement(match))
        last = match["end"]
    out.append(text[last:])
    return "".join(out)


class SharedVectorsTest(unittest.TestCase):
    """The JS implementation is tested against the same vectors (js/test.mjs).

    Offsets in js/vectors.json are Python code-point offsets. The JS suite
    converts them to UTF-16 code-unit offsets for its own slice comparisons;
    the Python suite compares them directly.
    """

    def test_vectors_declare_full_expectations(self):
        for vector in VECTORS:
            with self.subTest(vector["text"]):
                self.assertIn("matches", vector)
                self.assertIn("redacted", vector)
                for match in vector["matches"]:
                    self.assertTrue(
                        MATCH_FIELDS <= set(match),
                        f"vector match missing fields: {MATCH_FIELDS - set(match)}",
                    )

    def test_vectors(self):
        for vector in VECTORS:
            with self.subTest(vector["text"]):
                text = vector["text"]
                found = detect(text)
                actual = [
                    {
                        "class": i.data_class,
                        "text": i.text,
                        "start": i.start,
                        "end": i.end,
                        "strength": i.strength,
                        "validated": i.validated,
                        "entity_type": i.entity_type,
                        "category": i.category,
                        "canonical": canonicalize(i.data_class, i.text),
                        "placeholder": PLACEHOLDERS[i.data_class],
                    }
                    for i in found
                ]
                self.assertEqual(
                    actual,
                    vector["matches"],
                    "ordered matches, fields, canonical values and placeholders must match",
                )
                self.assertEqual(
                    sorted({i.data_class for i in found}),
                    sorted(vector["classes"]),
                )
                self.assertEqual(
                    sorted({i.data_class for i in found if i.strength == "strong"}),
                    sorted(vector["strong"]),
                    "strong classes must match too",
                )
                for index, item in enumerate(found):
                    self.assertEqual(
                        normalize_digits(text[item.start:item.end]),
                        item.text,
                        "offsets must slice the original text to the reported match",
                    )
                    self.assertEqual(
                        PLACEHOLDERS[item.data_class],
                        vector["matches"][index]["placeholder"],
                    )

                matches = vector["matches"]
                self.assertEqual(
                    vector["redacted"],
                    _expected_redaction(text, matches, lambda m: m["placeholder"]),
                )
                self.assertEqual(redact(text), vector["redacted"])
                self.assertEqual(
                    redact(text, "[X]"),
                    _expected_redaction(text, matches, lambda m: "[X]"),
                )
                self.assertEqual(
                    redact(text, {}),
                    _expected_redaction(text, matches, lambda m: "<masked>"),
                )
                mapping = {matches[0]["class"]: "[FIRST]"} if matches else {}
                self.assertEqual(
                    redact(text, mapping),
                    _expected_redaction(
                        text, matches, lambda m: mapping.get(m["class"], "<masked>")
                    ),
                )


if __name__ == "__main__":
    unittest.main()
