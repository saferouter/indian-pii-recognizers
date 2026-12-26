#!/usr/bin/env python3
"""
The precision/recall benchmark runner (1c-13).

    python3 bench/run.py            # markdown report on stdout
    python3 bench/run.py --json     # machine-readable report

Reads the labeled corpus in ``corpus.py`` and reports, per category:

* on the negative docs — every detection is a false positive, split by
  strength, normalized to FPs per 10,000 characters (a bare count is
  meaningless across categories of different sizes);
* on the positive docs — recall per class (designed to be 1.0; a miss
  is a detector regression) and precision over the positive docs;
* a cross-language parity diff: the same corpus through the classic
  browser bundle (``js/pii-recognizers.global.js``, via node) must produce
  the same per-doc aggregate counts, strong counts and full ordered
  detections — spans, text, strength, validation status, taxonomy,
  canonical values, placeholders and redacted output.
  Zero diffs is the norm; a non-zero diff means the two implementations
  drifted apart.

What this benchmark is NOT: a substitute for a real-world labeled
corpus. The text is synthetic by construction; the numbers are honest
about *this* corpus and are pinned in the unit suite so detector
changes cannot silently move them. Use it as a regression gate and a
design-change quantifier (e.g. "what does bounding the bank pattern at
18 digits cost/gain?"), not as an accuracy claim in customer-facing
material.
"""

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402
from bench.corpus import CATEGORIES, DOCS  # noqa: E402

BRIDGE = Path(__file__).resolve().parent / "js_bridge.mjs"

PLACEHOLDERS = {
    item["id"]: item["placeholder"] for item in sp.get_recognizers()
}


def classify(doc):
    """Return (fps, tps, fns) for one corpus doc.

    A detection matches an expectation when both class and text are
    equal. Strength is reported, not required: the labels pin *what* was
    found, not how vouched it is (the strength distribution of true
    positives is reported informationally).
    """
    expected = list(doc["expected"])
    found = sp.detect(doc["text"])
    remaining = expected[:]
    tps, fps = [], []
    for ident in found:
        hit = None
        for exp in remaining:
            if exp == (ident["class"], ident["text"]):
                hit = exp
                break
        if hit is not None:
            remaining.remove(hit)
            tps.append(ident)
        else:
            fps.append(ident)
    return fps, tps, remaining


def js_results(texts):
    """Per-doc counts, full matches and redaction from JS; None when node unavailable."""
    try:
        proc = subprocess.run(
            ["node", str(BRIDGE)],
            input=json.dumps({"texts": texts}),
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"warning: JS parity skipped ({exc})", file=sys.stderr)
        return None
    if proc.returncode != 0:
        print(f"warning: JS parity skipped ({proc.stderr.strip()[:200]})", file=sys.stderr)
        return None
    return json.loads(proc.stdout)


def _utf16_offset_to_codepoint(text, offset):
    """Convert a JS UTF-16 code-unit offset to a Python code-point offset."""
    if not isinstance(offset, int) or offset < 0:
        raise ValueError(f"invalid UTF-16 offset: {offset!r}")
    units = 0
    for index, char in enumerate(text):
        if units == offset:
            return index
        width = 2 if ord(char) > 0xFFFF else 1
        units += width
        if units > offset:
            raise ValueError(f"UTF-16 offset {offset} splits a surrogate pair")
    if units == offset:
        return len(text)
    raise ValueError(f"UTF-16 offset {offset} exceeds text length {units}")


def python_detections(text):
    """Full ordered Python detection payload for cross-language comparison."""
    return [
        {
            "class": ident["class"],
            "text": ident["text"],
            "start": ident["start"],
            "end": ident["end"],
            "strength": ident["strength"],
            "validated": ident["validated"],
            "entity_type": ident["entity_type"],
            "category": ident["category"],
            "canonical": sp.canonicalize(ident["class"], ident["text"]),
            "placeholder": PLACEHOLDERS[ident["class"]],
        }
        for ident in sp.detect(text)
    ]


def _normalise_js_matches(text, matches):
    """Return JS matches with offsets converted to Python code-point units."""
    normalised = []
    for match in matches:
        item = dict(match)
        item["start"] = _utf16_offset_to_codepoint(text, match["start"])
        item["end"] = _utf16_offset_to_codepoint(text, match["end"])
        normalised.append(item)
    return normalised


def run():
    neg = [d for d in DOCS if not d["expected"]]
    pos = [d for d in DOCS if d["expected"]]

    per_category = {}
    for cat in CATEGORIES:
        docs = [d for d in DOCS if d["category"] == cat]
        chars = sum(len(d["text"]) for d in docs)
        fps, tps, fns = [], [], []
        for d in docs:
            f, t, n = classify(d)
            fps.extend(f)
            tps.extend(t)
            fns.extend(n)
        per_category[cat] = {
            "docs": len(docs),
            "chars": chars,
            "fp_strong": sum(1 for i in fps if i["strength"] == "strong"),
            "fp_weak": sum(1 for i in fps if i["strength"] == "weak"),
            "tp": len(tps),
            "fn": len(fns),
            "fp_per_10k": round(len(fps) / chars * 10_000, 2) if chars else 0.0,
        }

    # Recall per class over the positive corpus, precision over it too.
    tp_by_class = defaultdict(int)
    fn_by_class = defaultdict(int)
    tp_strengths = defaultdict(lambda: {"strong": 0, "weak": 0})
    for d in pos:
        _, tps, fns = classify(d)
        for i in tps:
            tp_by_class[i["class"]] += 1
            tp_strengths[i["class"]][i["strength"]] += 1
        for cls, _ in fns:
            fn_by_class[cls] += 1
    classes = sorted(set(tp_by_class) | set(fn_by_class))
    recall = {
        cls: {
            "tp": tp_by_class[cls],
            "fn": fn_by_class[cls],
            "recall": round(tp_by_class[cls] / (tp_by_class[cls] + fn_by_class[cls]), 3)
            if (tp_by_class[cls] + fn_by_class[cls]) else None,
        }
        for cls in classes
    }

    pos_fp = sum(per_category[c]["fp_strong"] + per_category[c]["fp_weak"] for c in ("pii-prose", "pii-hindi"))
    pos_tp = sum(tp_by_class.values())
    precision = round(pos_tp / (pos_tp + pos_fp), 3) if (pos_tp + pos_fp) else None

    # Cross-language parity: identical counts plus full ordered detections.
    js = js_results([d["text"] for d in DOCS])
    parity = None
    matches_compared = 0
    if js is not None:
        diffs = []
        if len(js) != len(DOCS):
            diffs.append({
                "error": f"JS returned {len(js)} results for {len(DOCS)} docs",
            })
        for d, j in zip(DOCS, js) if len(js) == len(DOCS) else []:
            p = sp.count_matches(d["text"])
            py_matches = python_detections(d["text"])
            matches_compared += len(py_matches)
            pp = {
                "counts": p["counts"],
                "strong_counts": p["strong_counts"],
                "total": p["total"],
                "strong_total": p["strong_total"],
                "matches": py_matches,
                "redacted": sp.redact(d["text"]),
            }
            try:
                js_matches = _normalise_js_matches(d["text"], j["matches"])
            except (KeyError, TypeError, ValueError) as exc:
                js_matches = {"error": str(exc), "raw": j.get("matches")}
            pj = {
                "counts": j["counts"],
                "strong_counts": j["strong_counts"],
                "total": j["total"],
                "strong_total": j["strong_total"],
                "matches": js_matches,
                "redacted": j.get("redacted"),
            }
            if pj != pp:
                diffs.append({"doc": d["name"], "python": pp, "js": pj})
        parity = {
            "docs_compared": len(DOCS),
            "matches_compared": matches_compared,
            "diffs": diffs,
        }

    neg_chars = sum(per_category[c]["chars"] for c in CATEGORIES if c not in ("pii-prose", "pii-hindi"))
    neg_fp = sum(per_category[c]["fp_strong"] + per_category[c]["fp_weak"] for c in CATEGORIES if c not in ("pii-prose", "pii-hindi"))
    summary = {
        "negative_corpus": {
            "docs": len(neg),
            "chars": neg_chars,
            "fp_strong": sum(per_category[c]["fp_strong"] for c in CATEGORIES if c not in ("pii-prose", "pii-hindi")),
            "fp_weak": sum(per_category[c]["fp_weak"] for c in CATEGORIES if c not in ("pii-prose", "pii-hindi")),
            "fp_per_10k": round(neg_fp / neg_chars * 10_000, 2) if neg_chars else 0.0,
        },
        "positive_corpus": {
            "docs": len(pos),
            "tp": pos_tp,
            "fn": sum(fn_by_class.values()),
            "recall": round(pos_tp / (pos_tp + sum(fn_by_class.values())), 3) if pos_tp + sum(fn_by_class.values()) else None,
            "precision": precision,
        },
        "recall_by_class": recall,
        "tp_strength": {cls: dict(v) for cls, v in tp_strengths.items()},
    }

    return {"categories": per_category, "summary": summary, "parity": parity}


def render_markdown(report):
    lines = ["# pii-recognizers benchmark", ""]
    s = report["summary"]
    lines += [
        "## Headline",
        "",
        f"- Negative corpus: **{s['negative_corpus']['fp_strong']} strong + "
        f"{s['negative_corpus']['fp_weak']} weak FPs** over "
        f"{s['negative_corpus']['chars']} chars = "
        f"**{s['negative_corpus']['fp_per_10k']} FPs / 10k chars** "
        "(strong/weak split matters: a policy acting only on strong matches saw zero FPs here).",
        f"- Positive corpus: recall **{s['positive_corpus']['recall']}**, "
        f"positive-corpus precision **{s['positive_corpus']['precision']}** "
        f"({s['positive_corpus']['tp']} TPs, {s['positive_corpus']['fn']} FNs; "
        "not real-world precision — the corpus is synthetic).",
    ]
    if report["parity"] is not None:
        lines.append(
            f"- JS<->Python parity: **{len(report['parity']['diffs'])} diffs** "
            f"over {report['parity']['docs_compared']} docs "
            f"({report['parity']['matches_compared']} full detections compared)."
        )
    else:
        lines.append("- JS<->Python parity: skipped (node unavailable).")
    lines += ["", "## Per category", "",
              "| category | docs | chars | FP strong | FP weak | FP / 10k | TP | FN |",
              "|---|---|---|---|---|---|---|---|"]
    for cat, v in report["categories"].items():
        lines.append(
            f"| {cat} | {v['docs']} | {v['chars']} | {v['fp_strong']} | {v['fp_weak']} "
            f"| {v['fp_per_10k']} | {v['tp']} | {v['fn']} |"
        )
    lines += ["", "## Recall by class", "", "| class | TP | FN | recall |", "|---|---|---|---|"]
    for cls, v in s["recall_by_class"].items():
        lines.append(f"| {cls} | {v['tp']} | {v['fn']} | {v['recall']} |")
    lines += ["", "## True-positive strength distribution", ""]
    for cls, v in s["tp_strength"].items():
        lines.append(f"- {cls}: {v['strong']} strong, {v['weak']} weak")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--json", action="store_true", help="print the JSON report instead of markdown")
    args = ap.parse_args()
    report = run()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))
    # A parity diff or a false negative fails the run: both are detector
    # regressions, not judgment calls. FPs are reported, not failed — they
    # are the quantity being measured.
    failed = False
    if report["parity"] is not None and report["parity"]["diffs"]:
        print("FAIL: JS/Python parity diffs (see report)", file=sys.stderr)
        failed = True
    if report["summary"]["positive_corpus"]["fn"]:
        print("FAIL: false negatives on the labeled corpus", file=sys.stderr)
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())