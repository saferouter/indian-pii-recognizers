#!/usr/bin/env python3
"""Generate shared taxonomy metadata from the Python registry definitions."""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402

CATEGORIES = {
    "identity": "Identity",
    "financial": "Financial",
    "tax_business": "Tax and business",
    "contact": "Contact",
    "healthcare": "Healthcare",
    "personal": "Personal information",
}


def main():
    from saferouter_pii.registry.registry import all_recognizers

    recognizers = []
    for spec in all_recognizers():
        meta = spec.metadata()
        meta["priority"] = spec.priority
        recognizers.append(meta)
    payload = {
        "schema_version": 1,
        "categories": CATEGORIES,
        "regions": ["GLOBAL", "IN", "US", "SG", "EU"],
        "recognizers": recognizers,
    }
    shared = ROOT / "shared" / "taxonomy.json"
    shared.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    js_data = ROOT / "js" / "core" / "taxonomy-data.js"
    js_data.parent.mkdir(parents=True, exist_ok=True)
    js_data.write_text(
        "// Generated from shared/taxonomy.json by scripts/build_taxonomy.py.\n"
        "export const TAXONOMY = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n"
    )
    print(f"wrote {shared} and {js_data} ({len(recognizers)} recognizers)")


if __name__ == "__main__":
    main()
