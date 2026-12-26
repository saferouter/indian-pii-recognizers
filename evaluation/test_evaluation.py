"""Tests for the isolated evaluation framework.

These live outside ``tests/`` so the ordinary unit suite (which must run
without Node.js for Python-only changes) stays separate from the
evaluation harness.  Run explicitly with::

    python3 -m unittest evaluation.test_evaluation -v
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evaluation.run import (
    CLASSES,
    CORPUS_PATH,
    JS_RUNNER,
    SCHEMA_VERSION,
    _metric_counts,
    evaluate_combined,
    evaluate_python,
    expected_redaction,
    load_corpus,
    match_predictions,
    reconstruct_redaction,
    score_document,
)

ROOT = Path(__file__).resolve().parents[1]
BASELINE_REPORT_PATH = ROOT / "evaluation" / "reports" / "report.json"
BASELINE_REPORT_MD_PATH = ROOT / "evaluation" / "reports" / "report.md"
CURRENT_REPORT_PATH = ROOT / "evaluation" / "reports" / "phase-5.1-report.json"
CURRENT_REPORT_MD_PATH = ROOT / "evaluation" / "reports" / "phase-5.1-report.md"
# The archived Phase 5 baseline was produced against the corpus as it was
# labelled before the legacy-interface cleanup renamed `creditcard` to
# `credit_card`; its digest is pinned here so the archived report stays
# verifiable without resurrecting the old labels.
BASELINE_CORPUS_SHA256 = (
    "73f1993d13cbd3d9b45eb43d816352f730d10c43dde687aaff711fc8044bc408"
)
REQUIRED_CATEGORIES = {
    "clear-positive",
    "context-dependent",
    "ambiguous",
    "difficult-negative",
    "mixed-language-indian-script",
    "unicode-digits",
    "overlap-adjacent",
}
HAS_NODE = shutil.which("node") is not None


class CorpusIntegrityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus, cls.digest = load_corpus()

    def test_corpus_covers_all_twenty_six_classes(self):
        # The hand-labelled corpus exercises 26 canonical classes (the
        # legacy `creditcard` id was renamed to `credit_card` in the
        # legacy-interface cleanup; labels were renamed by hand, never
        # generated).
        labelled = {label["class"] for doc in self.corpus["documents"] for label in doc["labels"]}
        self.assertEqual(len(labelled), 26)
        self.assertTrue(labelled <= set(CLASSES))
        self.assertNotIn("creditcard", labelled)
        self.assertIn("credit_card", labelled)

    def test_required_categories_are_present(self):
        categories = {doc["category"] for doc in self.corpus["documents"]}
        self.assertEqual(categories, REQUIRED_CATEGORIES)

    def test_corpus_has_positives_negatives_scripts_and_offsets(self):
        docs = self.corpus["documents"]
        self.assertGreaterEqual(len(docs), 26)
        self.assertTrue(any(doc["labels"] for doc in docs))
        self.assertTrue(any(not doc["labels"] for doc in docs))
        self.assertTrue(any(tag == "adjacent" for doc in docs for tag in doc.get("tags", [])))
        self.assertTrue(any(tag == "overlap" for doc in docs for tag in doc.get("tags", [])))
        self.assertTrue(any(tag == "astral" for doc in docs for tag in doc.get("tags", [])))
        self.assertTrue(
            any(not doc["text"].isascii() for doc in docs if doc["category"] == "mixed-language-indian-script")
        )
        unicode_docs = [doc for doc in docs if doc["category"] == "unicode-digits"]
        self.assertTrue(unicode_docs)
        for doc in unicode_docs:
            self.assertTrue(doc["labels"], doc["id"])
            self.assertTrue(any(not label["surface"].isascii() for label in doc["labels"]), doc["id"])

    def test_every_label_has_exact_class_and_span(self):
        for doc in self.corpus["documents"]:
            text = doc["text"]
            previous_end = 0
            for label in doc["labels"]:
                self.assertIn(label["class"], CLASSES)
                self.assertIsInstance(label["start"], int)
                self.assertIsInstance(label["end"], int)
                self.assertLess(label["start"], label["end"])
                self.assertGreaterEqual(label["start"], previous_end)
                self.assertLessEqual(label["end"], len(text))
                self.assertEqual(text[label["start"] : label["end"]], label["surface"])
                previous_end = label["end"]

    def test_current_report_is_reproducible(self):
        self.assertTrue(
            CURRENT_REPORT_PATH.exists(),
            "run evaluation/run.py --output-dir /tmp/evaluation-report and "
            "save the result as phase-5.1-report.json/.md",
        )
        self.assertTrue(CURRENT_REPORT_MD_PATH.exists())
        committed = json.loads(CURRENT_REPORT_PATH.read_text(encoding="utf-8"))
        if HAS_NODE:
            regenerated = evaluate_combined(CORPUS_PATH)
            self.assertEqual(committed, regenerated)
        else:
            # The committed report includes both engines; verify at least
            # the embedded Python section without requiring Node.js.
            self.assertIn("python", committed.get("engines", {}))
            self.assertIn("javascript", committed.get("engines", {}))

    def test_phase5_baseline_report_is_preserved(self):
        # The original Phase 5 report is immutable reference data; Phase 5.1
        # improvements are reported separately so progress stays measurable.
        self.assertTrue(BASELINE_REPORT_PATH.exists())
        self.assertTrue(BASELINE_REPORT_MD_PATH.exists())
        baseline = json.loads(BASELINE_REPORT_PATH.read_text(encoding="utf-8"))
        expected_summary = {
            "documents": 87,
            "expected": 78,
            "predicted": 87,
            "tp": 75,
            "fp": 12,
            "fn": 3,
            "precision": 0.862069,
            "recall": 0.961538,
            "f1": 0.909091,
            "macro": {"precision": 0.89272, "recall": 0.966667, "f1": 0.914164},
            "partial_spans": 2,
            "class_mismatches": 0,
        }
        self.assertEqual(baseline["engines"]["python"]["summary"], expected_summary)
        self.assertEqual(baseline["engines"]["javascript"]["summary"], expected_summary)
        # The archived report refers to the pre-rename corpus labels.
        self.assertEqual(
            baseline["engines"]["python"]["corpus"]["sha256"],
            BASELINE_CORPUS_SHA256,
        )
        self.assertIn("Engine: python", BASELINE_REPORT_MD_PATH.read_text(encoding="utf-8"))

    def test_phase5_1_does_not_regress_preserved_baseline(self):
        baseline = json.loads(BASELINE_REPORT_PATH.read_text(encoding="utf-8"))
        current = json.loads(CURRENT_REPORT_PATH.read_text(encoding="utf-8"))
        for engine in ("python", "javascript"):
            before = baseline["engines"][engine]["summary"]
            after = current["engines"][engine]["summary"]
            self.assertGreaterEqual(after["tp"], before["tp"])
            self.assertLessEqual(after["fp"], before["fp"])
            self.assertLessEqual(after["fn"], before["fn"])
            self.assertLessEqual(after["partial_spans"], before["partial_spans"])
            self.assertLessEqual(
                after["class_mismatches"], before["class_mismatches"]
            )
            self.assertGreaterEqual(after["precision"], before["precision"])
            self.assertGreaterEqual(after["recall"], before["recall"])
            self.assertGreaterEqual(after["f1"], before["f1"])
        self.assertEqual(current["engines"]["python"]["summary"]["tp"], 78)
        self.assertEqual(current["engines"]["python"]["summary"]["fp"], 0)
        self.assertEqual(current["engines"]["python"]["summary"]["fn"], 0)
        self.assertTrue(current["parity"]["equivalent"])


class MatchingMetricTest(unittest.TestCase):
    def _labels(self):
        return [
            {"class": "pan", "start": 0, "end": 10, "surface": "ABCDE1234F"},
            {"class": "email", "start": 15, "end": 30, "surface": "a@example.com"},
        ]

    def _pred(self, cls, start, end, source=None):
        return {
            "class": cls,
            "entity_type": "IN_X",
            "category": "x",
            "start": start,
            "end": end,
            "source_text": source or ("x" * (end - start)),
            "matched_text": source or ("x" * (end - start)),
            "strength": "strong",
            "validated": False,
            "canonical": source or ("x" * (end - start)),
        }

    def test_exact_class_and_span_matches(self):
        labels = self._labels()
        preds = [self._pred("pan", 0, 10), self._pred("email", 15, 30)]
        result = match_predictions(labels, preds)
        self.assertEqual(result["tp"], 2)
        self.assertEqual(result["false_positives"], [])
        self.assertEqual(result["false_negatives"], [])
        self.assertEqual(result["partial_matches"], [])
        self.assertEqual(result["class_mismatches"], [])

    def test_partial_span_is_reported_separately_and_counts_fp_fn(self):
        labels = self._labels()[:1]
        preds = [self._pred("pan", 0, 12)]
        result = match_predictions(labels, preds)
        self.assertEqual(result["tp"], 0)
        self.assertEqual(len(result["false_positives"]), 1)
        self.assertEqual(result["false_positives"][0]["kind"], "partial_span")
        self.assertEqual(len(result["false_negatives"]), 1)
        self.assertEqual(result["false_negatives"][0]["kind"], "partial_span")
        self.assertEqual(len(result["partial_matches"]), 1)
        self.assertEqual(result["partial_matches"][0]["overlap_chars"], 10)
        self.assertEqual(result["partial_matches"][0]["overlap_ratio_expected"], 1.0)
        self.assertAlmostEqual(result["partial_matches"][0]["overlap_ratio_predicted"], 0.833333)
        self.assertEqual(result["class_mismatches"], [])

    def test_wrong_class_overlap_is_reported_separately(self):
        labels = self._labels()[:1]
        preds = [self._pred("email", 0, 10)]
        result = match_predictions(labels, preds)
        self.assertEqual(result["tp"], 0)
        self.assertEqual(result["false_positives"][0]["kind"], "class_mismatch")
        self.assertEqual(result["false_negatives"][0]["kind"], "class_mismatch")
        self.assertEqual(len(result["class_mismatches"]), 1)
        self.assertTrue(result["class_mismatches"][0]["exact_span"])
        self.assertEqual(result["partial_matches"], [])

    def test_identical_span_different_class_is_not_a_true_positive(self):
        result = match_predictions(
            [{"class": "pan", "start": 0, "end": 5, "surface": "ABCDE"}],
            [self._pred("email", 0, 5)],
        )
        self.assertEqual(result["tp"], 0)
        self.assertEqual(len(result["false_positives"]), 1)
        self.assertEqual(len(result["false_negatives"]), 1)

    def test_metric_formulas_handle_zero_denominators(self):
        self.assertEqual(
            _metric_counts(0, 0, 0),
            {"precision": 0.0, "recall": 0.0, "f1": 0.0},
        )
        metrics = _metric_counts(3, 1, 1)
        self.assertEqual(metrics["precision"], 0.75)
        self.assertEqual(metrics["recall"], 0.75)
        self.assertEqual(metrics["f1"], 0.75)


class RedactionEvaluationTest(unittest.TestCase):
    def test_redaction_uses_label_spans_and_preserves_surrounding_text(self):
        text = "🙂 PAN ABCPJ1234F; email a@example.com"
        doc = {
            "id": "d1",
            "category": "clear-positive",
            "text": text,
            "labels": [
                {"class": "pan", "start": 6, "end": 16, "surface": "ABCPJ1234F"},
                {"class": "email", "start": 24, "end": 37, "surface": "a@example.com"},
            ],
        }
        # Python code-point offsets: the leading emoji is one code point.
        self.assertEqual(text[6:16], "ABCPJ1234F")
        self.assertEqual(text[24:37], "a@example.com")
        expected = expected_redaction(text, doc["labels"])
        self.assertEqual(expected, "🙂 PAN <PAN>; email <EMAIL_ADDRESS>")
        predictions = [
            {
                "class": "pan",
                "start": 6,
                "end": 16,
                "source_text": "ABCPJ1234F",
                "matched_text": "ABCPJ1234F",
                "strength": "strong",
                "entity_type": "IN_PAN",
                "category": "tax_business",
                "validated": False,
                "canonical": "ABCPJ1234F",
            },
            {
                "class": "email",
                "start": 24,
                "end": 37,
                "source_text": "a@example.com",
                "matched_text": "a@example.com",
                "strength": "strong",
                "entity_type": "IN_EMAIL",
                "category": "contact",
                "validated": False,
                "canonical": "a@example.com",
            },
        ]
        result = score_document(doc, predictions, expected)
        self.assertTrue(result["redaction"]["exact"])
        self.assertTrue(result["redaction"]["surrounding_text_preserved"])
        self.assertEqual(result["redaction"]["offset_errors"], [])
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (2, 0, 0))

    def test_redaction_detects_wrong_span_and_offset_errors(self):
        text = "PAN ABCPJ1234F, next"
        labels = [{"class": "pan", "start": 4, "end": 14, "surface": "ABCPJ1234F"}]
        predicted = [
            {
                "class": "pan",
                "start": 4,
                "end": 15,
                "source_text": "ABCPJ1234F,",
                "matched_text": "ABCPJ1234F,",
                "strength": "strong",
                "entity_type": "IN_PAN",
                "category": "tax_business",
                "validated": False,
                "canonical": "ABCPJ1234F",
            }
        ]
        actual = "PAN <PAN> next"
        result = score_document(
            {"id": "d", "category": "ambiguous", "text": text, "labels": labels},
            predicted,
            actual,
        )
        self.assertFalse(result["redaction"]["exact"])
        self.assertTrue(result["redaction"]["surrounding_text_preserved"])
        reconstructed, errors = reconstruct_redaction(text, [{"class": "pan", "start": 99, "end": 100}])
        self.assertEqual(errors, ["invalid span (99, 100) for pan"])
        self.assertIsInstance(reconstructed, str)


class RunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus, cls.digest = load_corpus()
        cls.python_report = evaluate_python(cls.corpus, cls.digest)

    def test_python_report_is_deterministic_and_complete(self):
        again = evaluate_python(self.corpus, self.digest)
        self.assertEqual(self.python_report, again)
        self.assertEqual(self.python_report["schema_version"], SCHEMA_VERSION)
        self.assertEqual(self.python_report["engine"], "python")
        self.assertEqual(
            set(self.python_report["by_class"]),
            set(
                label["class"]
                for doc in self.corpus["documents"]
                for label in doc["labels"]
            ),
        )
        self.assertEqual(
            set(self.python_report["by_category"]),
            REQUIRED_CATEGORIES,
        )
        for cls, metrics in self.python_report["by_class"].items():
            for key in (
                "expected",
                "predicted",
                "tp",
                "fp",
                "fn",
                "precision",
                "recall",
                "f1",
            ):
                self.assertIn(key, metrics, (cls, key))
            self.assertEqual(metrics["expected"], metrics["tp"] + metrics["fn"])
            self.assertEqual(metrics["predicted"], metrics["tp"] + metrics["fp"])
        summary = self.python_report["summary"]
        self.assertEqual(summary["expected"], sum(len(d["labels"]) for d in self.corpus["documents"]))
        self.assertEqual(summary["fp"], len(self.python_report["failures"]["false_positives"]))
        self.assertEqual(summary["fn"], len(self.python_report["failures"]["false_negatives"]))
        self.assertEqual(
            summary["partial_spans"],
            len(self.python_report["failures"]["partial_matches"]),
        )
        for fp in self.python_report["failures"]["false_positives"]:
            self.assertIn("doc_id", fp)
            self.assertIn("kind", fp)
        for fn in self.python_report["failures"]["false_negatives"]:
            self.assertIn("doc_id", fn)
            self.assertIn("kind", fn)

    def test_python_cli_json_and_output_dir(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "evaluation" / "run.py"), "--engine", "python", "--json"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report, self.python_report)
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "evaluation" / "run.py"),
                    "--engine",
                    "python",
                    "--output-dir",
                    tmp,
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((Path(tmp) / "report.json").exists())
            md = (Path(tmp) / "report.md").read_text(encoding="utf-8")
            self.assertIn("### Per entity class", md)
            self.assertIn("### False positives", md)
            self.assertEqual(
                json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8")),
                self.python_report,
            )

    @unittest.skipUnless(HAS_NODE, "node is required for JavaScript evaluation")
    def test_javascript_runner_matches_python(self):
        combined = evaluate_combined(CORPUS_PATH)
        self.assertTrue(combined["parity"]["equivalent"])
        self.assertEqual(combined["parity"]["detection_diffs"], [])
        self.assertEqual(combined["parity"]["redaction_diffs"], [])
        self.assertEqual(combined["parity"]["metric_diffs"], [])
        js = combined["engines"]["javascript"]
        self.assertEqual(js["engine"], "javascript")
        self.assertEqual(js["summary"], self.python_report["summary"])
        self.assertEqual(js["by_class"], self.python_report["by_class"])
        self.assertEqual(js["by_category"], self.python_report["by_category"])
        self.assertEqual(js["redaction"], self.python_report["redaction"])
        proc = subprocess.run(
            [shutil.which("node"), str(JS_RUNNER), "--json"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        standalone = json.loads(proc.stdout)
        self.assertEqual(standalone, js)


if __name__ == "__main__":
    unittest.main()
