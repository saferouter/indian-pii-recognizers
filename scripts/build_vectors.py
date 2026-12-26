#!/usr/bin/env python3
"""Build shared/vectors.json from the legacy vectors and synthetic cases.

Expected values are snapshots from the Python implementation; the JavaScript
parity suite must produce the same fields.  Synthetic data only.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402

US = {"countries": ["US"], "include_global": False}
SG = {"countries": ["SG"], "include_global": False}


def EU(code):
    return {"countries": [code], "include_global": False}


NEW_CASES = [
    # Global recognizers
    ("IBAN DE89 3704 0044 0532 0130 00", None),
    ("IBAN GB82 WEST 1234 5698 7654 32", None),
    ("IBAN FR76 3000 6000 0112 3456 7890 189", None),
    ("IBAN DE89 3704 0044 0532 0130 01", {"classes": ["iban"]}),
    ("+44 20 7946 0958", None),
    ("phone +44 20 7946 0958", None),
    ("+44 20", {"classes": ["phone"]}),
    # Global date of birth: formats, ambiguity, context and negatives
    ("DOB 25/12/1990", None),
    ("Date of birth: 12/25/1990", None),
    ("born 1990-12-25", None),
    ("DOB 1990/12/25", None),
    ("DOB 25-12-1990", None),
    ("DOB 12-25-1990", None),
    ("DOB 25.12.1990", None),
    ("DOB 1990.12.25", None),
    ("DOB 25 December 1990", None),
    ("DOB December 25, 1990", None),
    ("DOB December 25 1990", None),
    ("DOB 25-Dec-1990", None),
    ("DOB Dec 25, 1990", None),
    ("DOB 25 Dec 1990", None),
    ("DOB Dec 25 1990", None),
    ("DOB 25 décembre 1990", None),
    ("DOB 25. Dezember 1990", None),
    ("DOB 25 gennaio 1990", None),
    ("DOB 25 दिसंबर 1990", None),
    ("DOB 15 agosto 1990", None),
    ("DOB 25 grudnia 1990", None),
    ("DOB 04/05/1990", None),
    ("DOB 05/05/1990", None),
    ("DOB 13/05/1990", None),
    ("DOB 05/13/1990", None),
    ("DOB 29/02/1992", None),
    ("DOB 29/02/1991", None),
    ("DOB 31/02/1990", None),
    ("DOB 25/12/90", None),
    ("DOB 25/12", None),
    ("DOB 25 December", None),
    ("25/12/1990", {"classes": ["dob"]}),
    ("Invoice date: 25/12/1990", None),
    ("Transaction date: 25/12/1990", None),
    ("Expiry 25/12/1990", None),
    ("Issued on 25/12/1990", None),
    ("DOB: 25/12/1990. Expiry date: 04/05/1990", None),
    ("DOB: 01/02/1990; Invoice date: 01/02/1990", None),
    ("Invoice date: 01/02/1990; DOB: 01/02/1990", None),
    ("DOB: 01/02/1990; Expiry date: 01/02/1990", None),
    ("Date of birth: 13/05/1990; born 15/08/1990", None),
    ("Born 13/05/1990; DOB 15/08/1990", None),
    ("जन्म तिथि 15/08/1990", None),
    ("जन्म २५/१२/१९९०", None),
    ("janm tithi 15 August 1990", None),
    # Additional second positives for classes with a narrow shape.
    ("GSTIN 29AABCU9603R1ZJ", {"regions": ["IN"], "include_global": False}),
    ("ABHA address 12345678901234@sbx", {"regions": ["IN"], "include_global": False}),
    ("Landline +91 80 2345 6789", {"regions": ["IN"], "include_global": False}),
    ("Driving Licence MH-14-2011-0012345", {"regions": ["IN"], "include_global": False}),
    ("CIN L12345MH2020PLC000001", {"regions": ["IN"], "include_global": False}),
    ("DIN 07654321", {"regions": ["IN"], "include_global": False}),
    ("UTR RATN00001234567890", {"regions": ["IN"], "include_global": False}),
    # United States
    ("SSN 123-45-6789", US),
    ("SSN 123 45 6789", US),
    ("SSN 123456789", US),
    ("SSN 666-12-3456", US),
    ("SSN 123-00-6789", US),
    ("ITIN 912-70-1234", US),
    ("ITIN 912-45-1234", US),
    ("ITIN 900-70-1234", US),
    ("EIN 12-3456789", US),
    ("EIN 07-3456789", US),
    ("EIN 98-7654321", US),
    ("US passport 123456789", US),
    ("US passport C12345678", US),
    ("passport 12345678", {"classes": ["us_passport"]}),
    ("driver license CA1234567", US),
    ("driver license A1234567", US),
    ("driver license 12345678", US),
    ("driver license Z123456", US),
    ("routing 021000021", US),
    ("routing 021000022", US),
    ("routing 211370545", US),
    ("bank account 1234567890", US),
    ("bank account 12345678", US),
    ("order 1234567890", US),
    ("call +1 (415) 555-2671", US),
    ("call +1 415 555 2671", US),
    ("call 4155552671", US),
    ("call +1 (015) 555-2671", US),
    ("order 4155552671", US),
    # Singapore
    ("NRIC S6859080I", SG),
    ("NRIC T1680536F", SG),
    ("NRIC S6859080J", SG),
    ("FIN F5221211K", SG),
    ("FIN M9612050P", SG),
    ("FIN F5221211X", SG),
    ("UEN 00192200M", SG),
    ("UEN 197401143C", SG),
    ("UEN S16FC0121D", SG),
    ("UEN T01FC6132D", SG),
    ("UEN 00192200N", SG),
    ("call +65 8123 4567", SG),
    ("call 8123 4567", SG),
    ("8123 4567", {"classes": ["sg_phone"]}),
    ("order 81234567", SG),
    ("SG passport E1234567A", SG),
    ("SG passport K1234567A", SG),
    ("E1234567A", {"classes": ["sg_passport"]}),
    ("bank account 123456789", {"countries": ["SG"], "include_global": False, "classes": ["sg_bank_account"]}),
    ("bank account 123456789012", {"countries": ["SG"], "include_global": False, "classes": ["sg_bank_account"]}),
    ("bank account 12345678", {"countries": ["SG"], "include_global": False, "classes": ["sg_bank_account"]}),
    # Europe: one module per country
    ("Steuer-ID 86095742719", EU("DE")),
    ("Steuer-ID 86 095 742 719", EU("DE")),
    ("Steuer-ID 02476291358", EU("DE")),
    ("Steuer-ID 86095742710", EU("DE")),
    ("NIR 121127713123250", EU("FR")),
    ("NIR 1211277131232 50", EU("FR")),
    ("NIR 278112B05000286", EU("FR")),
    ("NIR 121127713123251", EU("FR")),
    ("Codice Fiscale RSSMRA85T10A562S", EU("IT")),
    ("Codice Fiscale RSSMRA80A01H501U", EU("IT")),
    ("Codice Fiscale RSSMRA85T10A562T", EU("IT")),
    ("DNI 12345678Z", EU("ES")),
    ("DNI 12345678A", EU("ES")),
    ("NIE X1234567L", EU("ES")),
    ("NIE Z1234567R", EU("ES")),
    ("NIE X1234567X", EU("ES")),
    ("BSN 123456782", EU("NL")),
    ("BSN 111222333", EU("NL")),
    ("BSN 123456789", EU("NL")),
    ("PESEL 44051401359", EU("PL")),
    ("PESEL 02070803628", EU("PL")),
    ("PESEL 85051012345", EU("PL")),
    ("HETU 131052-308T", EU("FI")),
    ("HETU 010101-0101", EU("FI")),
    ("HETU 131052-308U", EU("FI")),
    ("NIF 123456789", EU("PT")),
    ("NIF 501964843", EU("PT")),
    ("NIF 123456780", EU("PT")),
    ("National Register Number 85073003328", EU("BE")),
    ("National Register Number 90010100123", EU("BE")),
    ("National Register Number 85073003329", EU("BE")),
    ("Personnummer 850510-1009", EU("SE")),
    ("Personnummer 19850510-1009", EU("SE")),
    ("Personnummer 850510-1008", EU("SE")),
    ("Personnummer 20010510-1009", EU("SE")),
    # Filters, globals and composition
    ("PAN ABCDE1234F mail priya@example.com", None),
    ("PAN ABCDE1234F mail priya@example.com", {"regions": ["IN"]}),
    ("PAN ABCDE1234F mail priya@example.com", {"regions": ["IN"], "classes": ["pan"]}),
    ("PAN ABCDE1234F mail priya@example.com", {"regions": ["IN"], "include_global": False}),
    ("PAN ABCDE1234F mail priya@example.com", {"classes": []}),
    ("PAN ABCDE1234F mail priya@example.com", {"regions": [], "include_global": False}),
    ("PAN ABCDE1234F mail priya@example.com", {"regions": ["IN"], "countries": ["DE"]}),
    ("Steuer-ID 86095742719 DNI 12345678Z", {"regions": ["EU"], "classes": ["steuer_id", "dni"]}),
    ("Steuer-ID 86095742719 DNI 12345678Z", {"countries": ["FR"]}),
    ("card 4111 1111 1111 1111", {"classes": ["creditcard"]}),
    ("card 4111 1111 1111 1111", {"countries": ["US"], "classes": ["credit_card"]}),
    # Unicode digits and overlap crossing classes
    ("SSN १२३-४५-६७८९", US),
    ("Steuer-ID ८६०९५७४२७१९", EU("DE")),
    ("NIR १२११२७७१३१२३२५०", EU("FR")),
    ("PAN ABCDE1234F and card 4111 1111 1111 1111", None),
    ("IBAN DE89 3704 0044 0532 0130 00 card 4111 1111 1111 1111", None),
    ("SSN 123-45-6789 and SSN 987-65-4321", US),
]


def describe(text, options=None):
    found = sp.detect(text, options)
    matches = []
    for item in found:
        match = {
            "class": item["class"],
            "entity_type": item["entity_type"],
            "category": item["category"],
            "region": item["region"],
            "countries": item["countries"],
            "start": item["start"],
            "end": item["end"],
            "text": item["text"],
            "strength": item["strength"],
            "validated": item["validated"],
            "canonical": item["canonical"],
            "placeholder": item["placeholder"],
        }
        # Recognizer-specific extras (e.g. the DOB date metadata) are covered
        # by dedicated class suites; vectors keep the shared field contract.
        matches.append(match)
    vector = {
        "text": text,
        "classes": sorted({m["class"] for m in matches}),
        "strong": sorted({m["class"] for m in matches if m["strength"] == "strong"}),
        "matches": matches,
        "redacted": sp.redact(text, options=options) if options is not None else sp.redact(text),
    }
    if options is not None:
        vector["options"] = options
    return vector


def main():
    legacy_path = ROOT / "js" / "vectors.json"
    shared_path = ROOT / "shared" / "vectors.json"
    vectors = []
    if shared_path.exists():
        # Rebuilding: keep existing hand-curated vector corpus as base.
        existing = json.loads(shared_path.read_text())
    elif legacy_path.exists():
        existing = json.loads(legacy_path.read_text())
    else:
        existing = []
    seen = set()
    for vector in existing:
        text = vector["text"]
        options = vector.get("options")
        key = (text, json.dumps(options, sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        vectors.append(describe(text, options))
    # Legacy entries need the class alias migration from creditcard.
    for text, options in NEW_CASES:
        key = (text, json.dumps(options, sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        vectors.append(describe(text, options))
    shared_path.write_text(json.dumps(vectors, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {shared_path} ({len(vectors)} vectors)")


if __name__ == "__main__":
    main()
