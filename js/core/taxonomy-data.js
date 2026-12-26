// Generated from shared/taxonomy.json by scripts/build_taxonomy.py.
export const TAXONOMY = {
  "schema_version": 1,
  "categories": {
    "identity": "Identity",
    "financial": "Financial",
    "tax_business": "Tax and business",
    "contact": "Contact",
    "healthcare": "Healthcare",
    "personal": "Personal information"
  },
  "regions": [
    "GLOBAL",
    "IN",
    "US",
    "SG",
    "EU"
  ],
  "recognizers": [
    {
      "id": "email",
      "entity_type": "EMAIL_ADDRESS",
      "category": "contact",
      "region": "GLOBAL",
      "countries": [],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": true,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<EMAIL_ADDRESS>",
      "description": "Email address",
      "priority": 10
    },
    {
      "id": "nir",
      "entity_type": "FR_NIR",
      "category": "identity",
      "region": "EU",
      "countries": [
        "FR"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<FR_NIR>",
      "description": "French NIR / numéro de sécurité sociale (mod-97 key checked)",
      "priority": 15
    },
    {
      "id": "credit_card",
      "entity_type": "CREDIT_CARD",
      "category": "financial",
      "region": "GLOBAL",
      "countries": [],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [
        "creditcard"
      ],
      "placeholder": "<CREDIT_CARD>",
      "description": "Payment card number (Luhn checked)",
      "priority": 20
    },
    {
      "id": "iban",
      "entity_type": "IBAN_CODE",
      "category": "financial",
      "region": "GLOBAL",
      "countries": [
        "AD",
        "AE",
        "AL",
        "AT",
        "AZ",
        "BA",
        "BE",
        "BG",
        "BH",
        "BR",
        "BY",
        "CH",
        "CR",
        "CY",
        "CZ",
        "DE",
        "DJ",
        "DK",
        "DO",
        "EE",
        "EG",
        "ES",
        "FI",
        "FK",
        "FO",
        "FR",
        "GB",
        "GE",
        "GI",
        "GL",
        "GR",
        "GT",
        "HR",
        "HU",
        "IE",
        "IL",
        "IQ",
        "IS",
        "IT",
        "JO",
        "KW",
        "KZ",
        "LB",
        "LC",
        "LI",
        "LT",
        "LU",
        "LV",
        "LY",
        "MC",
        "MD",
        "ME",
        "MK",
        "MR",
        "MT",
        "MU",
        "NI",
        "NL",
        "NO",
        "OM",
        "PK",
        "PL",
        "PS",
        "PT",
        "QA",
        "RO",
        "RS",
        "SA",
        "SC",
        "SD",
        "SE",
        "SI",
        "SK",
        "SM",
        "SO",
        "ST",
        "SV",
        "TL",
        "TN",
        "TR",
        "UA",
        "VA",
        "VG",
        "XK",
        "YE"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<IBAN>",
      "description": "International Bank Account Number (mod-97 and country length checked)",
      "priority": 30
    },
    {
      "id": "dob",
      "entity_type": "DATE_OF_BIRTH",
      "category": "personal",
      "region": "GLOBAL",
      "countries": [],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [
        "date_of_birth"
      ],
      "placeholder": "<DATE_OF_BIRTH>",
      "description": "Date of birth (context required; calendar-validated; ambiguous day/month ordering preserved)",
      "priority": 40
    },
    {
      "id": "personnummer",
      "entity_type": "SE_PERSONNUMMER",
      "category": "identity",
      "region": "EU",
      "countries": [
        "SE"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<SE_PERSONNUMMER>",
      "description": "Swedish personnummer (birth date and Luhn checksum validated)",
      "priority": 90
    },
    {
      "id": "sg_phone",
      "entity_type": "SG_PHONE",
      "category": "contact",
      "region": "SG",
      "countries": [
        "SG"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<SG_PHONE>",
      "description": "Singapore phone number (+65 or bare 6/8/9 prefix, context required for bare)",
      "priority": 95
    },
    {
      "id": "aadhaar",
      "entity_type": "IN_AADHAAR",
      "category": "identity",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<AADHAAR>",
      "description": "Aadhaar UID (Verhoeff checked)",
      "priority": 100
    },
    {
      "id": "gstin",
      "entity_type": "IN_GSTIN",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<GSTIN>",
      "description": "GST identification number (mod-36 checked)",
      "priority": 110
    },
    {
      "id": "iec",
      "entity_type": "IN_IEC",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<IEC>",
      "description": "Import Export Code (context required)",
      "priority": 120
    },
    {
      "id": "pan",
      "entity_type": "IN_PAN",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PAN>",
      "description": "Permanent Account Number",
      "priority": 130
    },
    {
      "id": "abha_address",
      "entity_type": "IN_ABHA_ADDRESS",
      "category": "healthcare",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": true,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<ABHA_ADDRESS>",
      "description": "ABHA address (name@abdm / @sbx)",
      "priority": 140
    },
    {
      "id": "upi",
      "entity_type": "IN_UPI",
      "category": "financial",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": true,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<UPI_ID>",
      "description": "UPI ID / VPA",
      "priority": 150
    },
    {
      "id": "landline",
      "entity_type": "IN_LANDLINE",
      "category": "contact",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<LANDLINE>",
      "description": "Indian landline number (context required)",
      "priority": 160
    },
    {
      "id": "mobile91",
      "entity_type": "IN_MOBILE91",
      "category": "contact",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PHONE_NUMBER>",
      "description": "+91-prefixed Indian mobile number",
      "priority": 170
    },
    {
      "id": "mobile",
      "entity_type": "IN_MOBILE",
      "category": "contact",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PHONE_NUMBER>",
      "description": "Bare Indian mobile number",
      "priority": 180
    },
    {
      "id": "abha",
      "entity_type": "IN_ABHA",
      "category": "healthcare",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<ABHA_NUMBER>",
      "description": "ABHA / Health ID number",
      "priority": 190
    },
    {
      "id": "ifsc",
      "entity_type": "IN_IFSC",
      "category": "financial",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<IFSC_CODE>",
      "description": "IFSC bank branch code",
      "priority": 200
    },
    {
      "id": "passport",
      "entity_type": "IN_PASSPORT",
      "category": "identity",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PASSPORT>",
      "description": "Indian passport number",
      "priority": 210
    },
    {
      "id": "voter_id",
      "entity_type": "IN_VOTER_ID",
      "category": "identity",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<VOTER_ID>",
      "description": "Voter ID / EPIC number",
      "priority": 220
    },
    {
      "id": "driving_licence",
      "entity_type": "IN_DRIVING_LICENCE",
      "category": "identity",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<DRIVING_LICENCE>",
      "description": "Indian driving licence number",
      "priority": 230
    },
    {
      "id": "cin",
      "entity_type": "IN_CIN",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<CIN>",
      "description": "Corporate Identification Number (MCA)",
      "priority": 240
    },
    {
      "id": "llpin",
      "entity_type": "IN_LLPIN",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<LLPIN>",
      "description": "LLP Identification Number (MCA)",
      "priority": 250
    },
    {
      "id": "tan",
      "entity_type": "IN_TAN",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<TAN>",
      "description": "Tax Deduction and Collection Account Number",
      "priority": 260
    },
    {
      "id": "din",
      "entity_type": "IN_DIN",
      "category": "tax_business",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<DIN>",
      "description": "Director Identification Number (context required)",
      "priority": 270
    },
    {
      "id": "address",
      "entity_type": "IN_ADDRESS",
      "category": "personal",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<ADDRESS>",
      "description": "Indian residential address (heuristic, context required)",
      "priority": 290
    },
    {
      "id": "pincode",
      "entity_type": "IN_PINCODE",
      "category": "personal",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "low",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PINCODE>",
      "description": "Indian postal PIN code (context required)",
      "priority": 300
    },
    {
      "id": "name",
      "entity_type": "IN_NAME",
      "category": "personal",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "medium",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PERSON_NAME>",
      "description": "Indian person name (heuristic, context required)",
      "priority": 310
    },
    {
      "id": "utr",
      "entity_type": "IN_UTR",
      "category": "financial",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<UTR>",
      "description": "Financial transaction reference / UTR (context required)",
      "priority": 320
    },
    {
      "id": "ssn",
      "entity_type": "US_SSN",
      "category": "identity",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_SSN>",
      "description": "United States Social Security Number (structural SSA rules, no checksum)",
      "priority": 330
    },
    {
      "id": "itin",
      "entity_type": "US_ITIN",
      "category": "tax_business",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_ITIN>",
      "description": "United States Individual Taxpayer Identification Number",
      "priority": 340
    },
    {
      "id": "ein",
      "entity_type": "US_EIN",
      "category": "tax_business",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "medium",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<US_EIN>",
      "description": "United States Employer Identification Number (business identifier)",
      "priority": 350
    },
    {
      "id": "us_passport",
      "entity_type": "US_PASSPORT",
      "category": "identity",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_PASSPORT>",
      "description": "United States passport number (9 digits, context required)",
      "priority": 360
    },
    {
      "id": "us_drivers_license",
      "entity_type": "US_DRIVERS_LICENSE",
      "category": "identity",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_DRIVERS_LICENSE>",
      "description": "United States driver's licence (heuristic shapes for CA, FL, IL, NY, TX, PA; context required)",
      "priority": 370
    },
    {
      "id": "us_routing_number",
      "entity_type": "US_ROUTING_NUMBER",
      "category": "financial",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_ROUTING_NUMBER>",
      "description": "United States ABA routing transit number (checksum and prefix checked)",
      "priority": 380
    },
    {
      "id": "us_phone",
      "entity_type": "US_PHONE",
      "category": "contact",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_PHONE>",
      "description": "United States NANP phone number (area/exchange rules, +1 or context)",
      "priority": 400
    },
    {
      "id": "nric",
      "entity_type": "SG_NRIC",
      "category": "identity",
      "region": "SG",
      "countries": [
        "SG"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<SG_NRIC>",
      "description": "Singapore NRIC (S/T series, checksum validated)",
      "priority": 410
    },
    {
      "id": "fin",
      "entity_type": "SG_FIN",
      "category": "identity",
      "region": "SG",
      "countries": [
        "SG"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<SG_FIN>",
      "description": "Singapore FIN (F/G/M series, checksum validated)",
      "priority": 412
    },
    {
      "id": "uen",
      "entity_type": "SG_UEN",
      "category": "tax_business",
      "region": "SG",
      "countries": [
        "SG"
      ],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": true,
      "aliases": [],
      "placeholder": "<SG_UEN>",
      "description": "Singapore Unique Entity Number (business/entity identifier, checksum validated)",
      "priority": 414
    },
    {
      "id": "sg_passport",
      "entity_type": "SG_PASSPORT",
      "category": "identity",
      "region": "SG",
      "countries": [
        "SG"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<SG_PASSPORT>",
      "description": "Singapore passport number (E/K prefix; format only, context required)",
      "priority": 440
    },
    {
      "id": "steuer_id",
      "entity_type": "DE_STEUER_ID",
      "category": "tax_business",
      "region": "EU",
      "countries": [
        "DE"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<DE_STEUER_ID>",
      "description": "German Steuer-Identifikationsnummer (IdNr, ISO 7064 MOD 11,10 checked)",
      "priority": 500
    },
    {
      "id": "codice_fiscale",
      "entity_type": "IT_CODICE_FISCALE",
      "category": "tax_business",
      "region": "EU",
      "countries": [
        "IT"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<IT_CODICE_FISCALE>",
      "description": "Italian Codice Fiscale (16 characters, check character validated)",
      "priority": 520
    },
    {
      "id": "dni",
      "entity_type": "ES_DNI",
      "category": "identity",
      "region": "EU",
      "countries": [
        "ES"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<ES_DNI>",
      "description": "Spanish Documento Nacional de Identidad (mod-23 letter checked)",
      "priority": 530
    },
    {
      "id": "nie",
      "entity_type": "ES_NIE",
      "category": "identity",
      "region": "EU",
      "countries": [
        "ES"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<ES_NIE>",
      "description": "Spanish Número de Identidad de Extranjero (mod-23 letter checked)",
      "priority": 532
    },
    {
      "id": "bsn",
      "entity_type": "NL_BSN",
      "category": "identity",
      "region": "EU",
      "countries": [
        "NL"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<NL_BSN>",
      "description": "Dutch Burgerservicenummer (11-test checksum validated)",
      "priority": 540
    },
    {
      "id": "pesel",
      "entity_type": "PL_PESEL",
      "category": "identity",
      "region": "EU",
      "countries": [
        "PL"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PL_PESEL>",
      "description": "Polish PESEL (checksum and encoded birth date validated)",
      "priority": 550
    },
    {
      "id": "hetu",
      "entity_type": "FI_HETU",
      "category": "identity",
      "region": "EU",
      "countries": [
        "FI"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<FI_HETU>",
      "description": "Finnish henkilötunnus / HETU (date and mod-31 control character validated)",
      "priority": 560
    },
    {
      "id": "nif",
      "entity_type": "PT_NIF",
      "category": "tax_business",
      "region": "EU",
      "countries": [
        "PT"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PT_NIF>",
      "description": "Portuguese Número de Identificação Fiscal (mod-11 check digit validated)",
      "priority": 570
    },
    {
      "id": "national_register_number",
      "entity_type": "BE_NATIONAL_REGISTER_NUMBER",
      "category": "identity",
      "region": "EU",
      "countries": [
        "BE"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": true,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<BE_NATIONAL_REGISTER_NUMBER>",
      "description": "Belgian National Register Number (birth date and mod-97 check validated)",
      "priority": 580
    },
    {
      "id": "phone",
      "entity_type": "PHONE_NUMBER",
      "category": "contact",
      "region": "GLOBAL",
      "countries": [],
      "sensitivity": "medium",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<PHONE_NUMBER>",
      "description": "International phone number in E.164 form",
      "priority": 600
    },
    {
      "id": "bank",
      "entity_type": "IN_BANK",
      "category": "financial",
      "region": "IN",
      "countries": [
        "IN"
      ],
      "sensitivity": "high",
      "context_required": false,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<BANK_ACCOUNT>",
      "description": "Indian bank account number",
      "priority": 900
    },
    {
      "id": "us_bank_account",
      "entity_type": "US_BANK_ACCOUNT",
      "category": "financial",
      "region": "US",
      "countries": [
        "US"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<US_BANK_ACCOUNT>",
      "description": "United States bank account number (8-17 digits, context required)",
      "priority": 910
    },
    {
      "id": "sg_bank_account",
      "entity_type": "SG_BANK_ACCOUNT",
      "category": "financial",
      "region": "SG",
      "countries": [
        "SG"
      ],
      "sensitivity": "high",
      "context_required": true,
      "checksum_validated": false,
      "requires_at": false,
      "is_business_identifier": false,
      "aliases": [],
      "placeholder": "<SG_BANK_ACCOUNT>",
      "description": "Singapore bank account number (9-12 digits, no national checksum; context required)",
      "priority": 920
    }
  ]
};
