"""Shared Python / JavaScript vectors (shared/vectors.json).

Offsets in the vectors are Python code-point offsets.  The JavaScript suite
converts them to UTF-16 code-unit offsets before comparing spans.
"""

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp
VECTORS = json.loads((ROOT / "shared" / "vectors.json").read_text())
TAXONOMY = json.loads((ROOT / "shared" / "taxonomy.json").read_text())

MATCH_FIELDS = (
    "class",
    "entity_type",
    "category",
    "region",
    "countries",
    "start",
    "end",
    "text",
    "strength",
    "validated",
    "canonical",
    "placeholder",
)


def _detect(text, vector):
    options = vector.get("options")
    return sp.detect(text, options) if options is not None else sp.detect(text)


def _redact(text, vector, placeholder=None, use_options=True):
    options = vector.get("options") if use_options else None
    if placeholder is None:
        return sp.redact(text, options=options) if options is not None else sp.redact(text)
    if options is not None:
        found = sp.detect(text, options)
        out, last = [], 0
        for item in found:
            out.append(text[last:item["start"]])
            if isinstance(placeholder, dict):
                out.append(placeholder.get(item["class"], "<masked>"))
            elif placeholder:
                out.append(placeholder)
            else:
                out.append(item["placeholder"])
            last = item["end"]
        out.append(text[last:])
        return "".join(out)
    return sp.redact(text, placeholder)


class SharedVectorsTest(unittest.TestCase):
    def test_vectors_declare_full_expectations(self):
        self.assertGreaterEqual(len(VECTORS), 180)
        for vector in VECTORS:
            with self.subTest(vector["text"], options=vector.get("options")):
                self.assertIn("matches", vector)
                self.assertIn("redacted", vector)
                for match in vector["matches"]:
                    self.assertEqual(set(MATCH_FIELDS), set(match))

    def test_vectors(self):
        for vector in VECTORS:
            with self.subTest(vector["text"], options=vector.get("options")):
                text = vector["text"]
                found = _detect(text, vector)
                actual = [{field: item[field] for field in MATCH_FIELDS} for item in found]
                self.assertEqual(
                    actual,
                    vector["matches"],
                    "ordered matches and all result fields must match",
                )
                self.assertEqual(
                    sorted({item["class"] for item in found}),
                    sorted(vector["classes"]),
                )
                self.assertEqual(
                    sorted({item["class"] for item in found if item["strength"] == "strong"}),
                    sorted(vector["strong"]),
                    "strong classes must match too",
                )
                for item in found:
                    self.assertEqual(
                        sp.normalize_digits(text[item["start"]:item["end"]]),
                        item["text"],
                        "offsets must slice the original text to the reported match",
                    )

                matches = vector["matches"]
                self.assertEqual(_redact(text, vector), vector["redacted"])
                self.assertEqual(
                    _redact(text, vector, "[X]"),
                    _expected_redaction(text, matches, lambda _m: "[X]"),
                )
                self.assertEqual(
                    _redact(text, vector, {}),
                    _expected_redaction(text, matches, lambda _m: "<masked>"),
                )
                mapping = {matches[0]["class"]: "[FIRST]"} if matches else {}
                self.assertEqual(
                    _redact(text, vector, mapping),
                    _expected_redaction(
                        text, matches, lambda m: mapping.get(m["class"], "<masked>")
                    ),
                )

                result = (
                    sp.count_matches(text, vector["options"])
                    if vector.get("options") is not None
                    else sp.count_matches(text)
                )
                counts = {}
                strong_counts = {}
                for item in matches:
                    counts[item["class"]] = counts.get(item["class"], 0) + 1
                    if item["strength"] == "strong":
                        strong_counts[item["class"]] = strong_counts.get(item["class"], 0) + 1
                self.assertEqual(result["counts"], counts)
                self.assertEqual(result["total"], len(matches))
                self.assertEqual(result["strong_counts"], strong_counts)
                self.assertEqual(result["strong_total"], sum(strong_counts.values()))


def _expected_redaction(text, matches, replacement):
    out, last = [], 0
    for match in matches:
        out.append(text[last:match["start"]])
        out.append(replacement(match))
        last = match["end"]
    out.append(text[last:])
    return "".join(out)


class TaxonomyTest(unittest.TestCase):
    def test_taxonomy_matches_live_registry(self):
        live = sp.get_recognizers()
        self.assertEqual(len(live), 53)
        self.assertEqual(
            [item["id"] for item in live],
            [item["id"] for item in TAXONOMY["recognizers"]],
        )
        for recorded, current in zip(TAXONOMY["recognizers"], live):
            self.assertEqual(recorded, current)
        self.assertEqual(
            [item["id"] for item in live if item["region"] == "GLOBAL"],
            ["email", "credit_card", "iban", "dob", "phone"],
        )
        self.assertEqual(len([i for i in live if i["region"] == "IN"]), 23)
        self.assertEqual(len([i for i in live if i["region"] == "US"]), 8)
        self.assertEqual(len([i for i in live if i["region"] == "SG"]), 6)
        self.assertEqual(len([i for i in live if i["region"] == "EU"]), 11)
        self.assertEqual(
            TAXONOMY["regions"], ["GLOBAL", "IN", "US", "SG", "EU"]
        )
        self.assertEqual(set(TAXONOMY["categories"]), set(i["category"] for i in live))


if __name__ == "__main__":
    unittest.main()
