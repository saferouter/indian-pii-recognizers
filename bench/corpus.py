"""
The precision/recall benchmark corpus (1c-13).

Hand-written and deterministic — no RNG — so a pinned number in
tests/test_benchmark.py means the corpus, not a seed. Two halves:

* Negative docs (`expected` empty): clean prose/code/CSV in several
  languages and shapes, plus deliberate confusables (epoch timestamps,
  order ids, checksum-failing numbers). Everything the detector reports
  here is a false positive, split by strength — a governance policy
  acting only on strong matches has a different FP rate than one acting
  on everything, and both numbers matter.
* Positive docs (`expected` non-empty): labeled identifiers embedded in
  realistic text. Everything the detector misses here is a false
  negative; recall on this corpus is designed to be 1.0 — a miss is a
  detector regression, not a corpus subtlety.

Labels are (class, exact matched text) pairs. The matched text is what
`detect()` returns — post-normalization ASCII for Devanagari-source
docs. Labels respect priority (a GSTIN claims the span, its embedded
PAN is not labeled).
"""

CATEGORIES = (
    "clean-prose",   # English prose, no identifiers at all
    "clean-hindi",   # Devanagari prose (the normalization path), no PII
    "clean-code",    # logs / JSON / config: the FP sources engineers paste
    "clean-csv",     # digit-dense tabular text
    "confusable",    # looks like PII, labeled non-PII: near-miss probes
    "pii-prose",     # labeled identifiers embedded in English prose
    "pii-hindi",     # labeled identifiers written in Devanagari numerals
)

DOCS = [
    # --- clean-prose: the null result must actually be zero ----------------
    {
        "name": "prose-onboarding",
        "category": "clean-prose",
        "text": (
            "Onboarding takes about ten minutes. The team meets on Tuesdays at 10 am, "
            "and the reading list has four papers. Bring questions about the deployment "
            "diagram; the diagram lives in the wiki under 'Environments'. Lunch orders "
            "go to the front desk before noon."
        ),
        "expected": [],
    },
    {
        "name": "prose-mundane-numbers",
        "category": "clean-prose",
        "text": (
            "The office moved to the third floor in March 2024. Desk bookings expire "
            "after 2 hours of no-show, and the pantry closes at 7 pm. For the town hall, "
            "seats are first come; the hall holds 180 people. Budget reviews happen "
            "every quarter, and the forms are due by the fifth."
        ),
        "expected": [],
    },
    # --- clean-hindi: normalization must not manufacture detections --------
    {
        "name": "hindi-prose-amounts",
        "category": "clean-hindi",
        "text": (
            "यह पुस्तकालय सुबह नौ बजे खुलता है। सदस्यता शुल्क पाँच सौ रुपये (५००) प्रति "
            "वर्ष है, और छात्रों के लिए छूट है। दिसंबर २०२४ से पुस्तकें घर भेजी जा "
            "सकती हैं; शुल्क डाक से लगभग चालीस रुपये अतिरिक्त लगता है।"
        ),
        "expected": [],
    },
    # --- clean-code: the FP sources engineers actually paste ---------------
    {
        "name": "code-epoch-json-logs",
        "category": "clean-code",
        # 13-digit epoch-ms timestamps are shape-identical to an
        # ungrouped 13-digit bank account. Since Phase 5.1 the preceding
        # `"ts":` label disqualifies the shape-only candidates; keep this
        # doc pinned so that regression is caught.
        "text": (
            '{"ts": 1700000000123, "level": "info", "msg": "cache warm", "duration_ms": 8452, "status": 200}\n'
            '{"ts": 1700000060451, "level": "warn", "msg": "retrying upstream", "attempt": 2}\n'
            '{"ts": 1700000120777, "level": "error", "msg": "upstream timeout", "attempt": 3}'
        ),
        "expected": [],
    },
    {
        "name": "code-uuid-config",
        "category": "clean-code",
        # UUID/hex identifiers must NOT trip anything: their digit runs are
        # all shorter than the bank-account floor. This doc pins zero.
        "text": (
            'const buildId = "0e6d9c1e-6a5e-4c2e-9b1d-3f4a5b6c7d8e";\n'
            'const config = { port: 4030, timeoutMs: 30000, retries: 3, region: "ap-south-1" };\n'
            'const trace = "4bf92f3577b34da6a3ce929d0e0e4736";'
        ),
        "expected": [],
    },
    # --- clean-csv: digit-dense tabular text ------------------------------
    {
        "name": "csv-order-ids",
        "category": "clean-csv",
        # 10-digit order ids: the `order_id` header precedes every cell
        # within the negative-context lookbehind and disqualifies the
        # shape-only bank candidates.
        "text": (
            "order_id,qty,amount\n"
            "1000012345,2,499\n"
            "1000012346,1,1299\n"
            "1000012347,5,99\n"
        ),
        "expected": [],
    },
    {
        "name": "csv-utr-ledger",
        "category": "clean-csv",
        # 'utr' is not a positive bank-account keyword, but it is a
        # negative label: the preceding column header disqualifies the
        # 9-digit shape-only bank candidates in the rows below it.
        "text": (
            "date,utr,amount\n"
            "2024-03-01,123456789,1500.00\n"
            "2024-03-02,987654321,275.50\n"
        ),
        "expected": [],
    },
    # --- confusable: near-misses, labeled non-PII --------------------------
    {
        "name": "conf-card-bad-luhn",
        "category": "confusable",
        # A Luhn-failing 16-digit run is not a card. The nearby `card`
        # wording marks it as an invalid card shape so it is not
        # reinterpreted as a bank account.
        "text": "the saved card 4111 1111 1111 1112 was declined by the gateway.",
        "expected": [],
    },
    {
        "name": "conf-aadhaar-bad-checksum",
        "category": "confusable",
        # Checksum-failing Aadhaar: the aadhaar class rejects it, and the
        # nearby `aadhaar` wording keeps the 12-digit shape from falling
        # through as a bank account.
        "text": "the form asked for aadhaar 2345 6789 0125 but the field was left blank.",
        "expected": [],
    },
    {
        "name": "conf-pan-example-bare",
        "category": "confusable",
        # The canonical example PAN has an invalid holder character 'D'.
        # Under the documentation/example phrase after it, it is rejected;
        # a real holder character would still be detected.
        "text": "quoting ABCDE1234F as the format example in the training deck.",
        "expected": [],
    },
    {
        "name": "conf-ifsc-lowercase-junk",
        "category": "confusable",
        # Fits the IFSC shape case-insensitively, but the preceding `sku`
        # label disqualifies this lowercase junk token. Bare lowercase
        # tokens remain weak candidates.
        "text": "the sku item0000001 shipped from the warehouse yesterday.",
        "expected": [],
    },
    {
        "name": "conf-gstin-bad-check-char",
        "category": "confusable",
        # A checksum-failing GSTIN is fully rejected — and the PAN-shaped
        # substring inside it does NOT fall through to the pan class: the
        # PAN pattern requires a word boundary, and inside "27AAACR…K1Z8"
        # the letters sit mid-token ('7' before them). Verified: zero
        # detections. Pinned here so a future PAN-regex relaxation that
        # starts emitting strong PANs from GSTIN fragments shows up as a
        # benchmark diff, not a silent behavior change.
        "text": "the draft invoice carried 27AAACR5055K1Z8 before the CA corrected it.",
        "expected": [],
    },
    {
        "name": "conf-tracking-10-digit",
        "category": "confusable",
        # A bare 10-digit tracking number: `tracking` is not a mobile
        # keyword, and its negative label rejects the shape-only candidate.
        "text": "tracking 8642751309 shows the parcel in transit since Monday.",
        "expected": [],
    },
    # --- pii-prose: labeled positives in English prose ---------------------
    {
        "name": "pii-aadhaar-context",
        "category": "pii-prose",
        "text": "The customer's Aadhaar number is 2345 6789 0124 as printed on the form.",
        "expected": [("aadhaar", "2345 6789 0124")],
    },
    {
        "name": "pii-pan-holder-valid",
        "category": "pii-prose",
        "text": "Her PAN is ABCPJ1234F and the KYC form is attached.",
        "expected": [("pan", "ABCPJ1234F")],
    },
    {
        "name": "pii-ifsc-uppercase",
        "category": "pii-prose",
        "text": "Send the transfer to HDFC0001234, branch Andheri West.",
        "expected": [("ifsc", "HDFC0001234")],
    },
    {
        "name": "pii-email",
        "category": "pii-prose",
        "text": "Reach the desk at support@example.com for anything urgent.",
        "expected": [("email", "support@example.com")],
    },
    {
        "name": "pii-upi",
        "category": "pii-prose",
        "text": "Pay the invoice to rajesh@okhdfcbank by Friday.",
        "expected": [("upi", "rajesh@okhdfcbank")],
    },
    {
        "name": "pii-mobile91",
        "category": "pii-prose",
        "text": "Call +91 98765 43210 before the window closes.",
        "expected": [("mobile91", "+91 98765 43210")],
    },
    {
        "name": "pii-bare-mobile",
        "category": "pii-prose",
        # Deliberately no mobile keyword: the bare 10-digit shape is the
        # only signal, and the label still says PII. Same shape as the
        # tracking-number confusable above — context is what separates
        # them, and where there is none, the detector is right to hedge.
        "text": "Her number is 9876543210; text her the venue address.",
        "expected": [("mobile", "9876543210")],
    },
    {
        "name": "pii-card-luhn-valid",
        "category": "pii-prose",
        "text": "The card 4111 1111 1111 1111 on file expires next year.",
        "expected": [("creditcard", "4111 1111 1111 1111")],
    },
    {
        "name": "pii-gstin",
        "category": "pii-prose",
        "text": "Quote GSTIN 27AAACR5055K1Z7 on the invoice header.",
        "expected": [("gstin", "27AAACR5055K1Z7")],
    },
    {
        "name": "pii-bank-context",
        "category": "pii-prose",
        "text": "The account 123456789012 belongs to the trust, per the branch letter.",
        "expected": [("bank", "123456789012")],
    },
    {
        "name": "pii-abha-context",
        "category": "pii-prose",
        "text": "His ABHA 12-3456-7890-1234-56 is linked in the portal.",
        "expected": [("abha", "12-3456-7890-1234-56")],
    },
    # --- pii-hindi: the Devanagari path must find real identifiers ---------
    {
        "name": "pii-hindi-aadhaar",
        "category": "pii-hindi",
        # Devanagari numerals normalize to ASCII before matching, so the
        # matched text is ASCII. Aadhaar carries no context keywords: a
        # checksum-valid match is strong on its own.
        "text": "आधार क्रमांक २३४५ ६७८९ ०१२४ प्रपत्र में दर्ज है।",
        "expected": [("aadhaar", "2345 6789 0124")],
    },
]


def negative_docs():
    """Docs where everything found is a false positive."""
    return [d for d in DOCS if not d["expected"]]


def positive_docs():
    """Docs with labeled identifiers (recall + precision measurement)."""
    return [d for d in DOCS if d["expected"]]