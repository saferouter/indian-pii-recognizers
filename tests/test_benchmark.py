import unittest

from bench.corpus import CATEGORIES, DOCS
from bench.run import run


class BenchmarkPins(unittest.TestCase):
    """Pinned benchmark numbers (1c-13).

    These are exact expected values on a deterministic corpus, not
    thresholds: any detector change that moves them must consciously
    re-pin the suite — that friction is the point.
    """

    @classmethod
    def setUpClass(cls):
        cls.report = run()

    def test_corpus_shape(self):
        self.assertEqual(len(DOCS), 25)
        self.assertEqual(len(CATEGORIES), 7)
        for cat in CATEGORIES:
            docs = [d for d in DOCS if d["category"] == cat]
            self.assertTrue(docs, f"empty category {cat}")

    def test_weak_false_positives_are_exactly_the_known_ones(self):
        per_cat = self.report["categories"]
        # Phase 5 pinned 13 weak FPs here (3 epoch-ms timestamps, 5 CSV
        # order/UTR cells, 5 confusables). Phase 5.1 rejected every one via
        # explicit negative labels, invalid-card/Aadhaar fallback guards
        # and documentation-example PAN rejection; re-pinned at zero.
        for cat in ("clean-prose", "clean-hindi", "clean-code", "clean-csv", "confusable"):
            self.assertEqual(per_cat[cat]["fp_weak"], 0, cat)
        self.assertEqual(per_cat["clean-prose"]["fp_per_10k"], 0.0)
        self.assertEqual(self.report["summary"]["negative_corpus"]["fp_weak"], 0)

    def test_strong_false_positives_are_exactly_the_known_one(self):
        # The unified recognizer package evaluates every region. Under that
        # scope the 9-digit UTR-ledger cell in ``csv-utr-ledger`` is a valid
        # Portuguese NIF (mod-11 checksum, strong) — a genuine detection,
        # not noise. It is the only strong FP and the corpus is otherwise
        # clean; a policy acting only on strong matches sees exactly this
        # one here.
        per_cat = self.report["categories"]
        for cat in ("clean-prose", "clean-hindi", "clean-code", "confusable", "pii-prose", "pii-hindi"):
            self.assertEqual(per_cat[cat]["fp_strong"], 0, cat)
        self.assertEqual(per_cat["clean-csv"]["fp_strong"], 1, "csv-utr-ledger")
        self.assertEqual(per_cat["clean-csv"]["fp_per_10k"], 69.44)
        summary = self.report["summary"]["negative_corpus"]
        self.assertEqual(summary["fp_strong"], 1)
        self.assertEqual(summary["fp_per_10k"], 5.89)

    def test_recall_is_complete_and_precision_is_one(self):
        s = self.report["summary"]
        self.assertEqual(s["positive_corpus"]["fn"], 0, "a labeled identifier was missed")
        self.assertEqual(s["positive_corpus"]["recall"], 1.0)
        self.assertEqual(s["positive_corpus"]["precision"], 1.0)
        # Every class with a labeled positive has recall 1.0.
        for cls, v in s["recall_by_class"].items():
            self.assertEqual(v["recall"], 1.0, cls)

    def test_every_labeled_class_is_exercised(self):
        # The positive corpus must cover all eleven classes; a class
        # absent from the labels is a benchmark gap, not a pass.
        self.assertEqual(len(self.report["summary"]["recall_by_class"]), 11)

    def test_js_parity_has_no_diffs(self):
        parity = self.report["parity"]
        self.assertIsNotNone(parity, "node unavailable: parity must run in CI")
        self.assertEqual(parity["docs_compared"], len(DOCS))
        self.assertEqual(parity["diffs"], [])

    def test_the_devanagari_positive_matches_ascii(self):
        # The Hindi doc's label is the POST-normalization ASCII text —
        # pinning that normalization feeds detection, not just counting.
        pii_hindi = [d for d in DOCS if d["category"] == "pii-hindi"][0]
        self.assertEqual(pii_hindi["expected"], [("aadhaar", "2345 6789 0124")])


if __name__ == "__main__":
    unittest.main()
