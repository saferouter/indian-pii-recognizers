import json
import pathlib
import unittest

from indian_pii import detect

VECTORS = json.loads((pathlib.Path(__file__).parent.parent / "js" / "vectors.json").read_text())


class SharedVectorsTest(unittest.TestCase):
    """The JS implementation is tested against the same vectors (js/test.mjs)."""

    def test_vectors(self):
        for vector in VECTORS:
            with self.subTest(vector["text"]):
                found = detect(vector["text"])
                self.assertEqual(
                    sorted({i.data_class for i in found}),
                    sorted(vector["classes"]),
                )
                if "strong" in vector:
                    self.assertEqual(
                        sorted({i.data_class for i in found if i.strength == "strong"}),
                        sorted(vector["strong"]),
                        "strong classes must match too",
                    )


if __name__ == "__main__":
    unittest.main()
