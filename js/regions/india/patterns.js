// Indian identifier shapes, context keywords and placeholders.
// These preserve the pre-existing Indian recognizer rules verbatim.

export const CLASSES = Object.freeze([
  'aadhaar', 'gstin', 'iec', 'pan', 'abha_address', 'upi', 'landline',
  'mobile91', 'mobile', 'abha', 'ifsc', 'passport', 'voter_id',
  'driving_licence', 'cin', 'llpin', 'tan', 'din', 'dob', 'address',
  'pincode', 'name', 'utr', 'bank',
]);

const INDIC_WORD_CLASS =
  '\\u0900-\\u0963\\u0970-\\u097f' + // Devanagari
  '\\u0980-\\u09e3\\u09f0-\\u09ff' + // Bengali
  '\\u0a01-\\u0a65\\u0a70-\\u0a7f' + // Gurmukhi
  '\\u0a81-\\u0ae5\\u0af0-\\u0aff' + // Gujarati
  '\\u0b01-\\u0b65\\u0b70-\\u0b7f' + // Oriya
  '\\u0b82-\\u0be5\\u0bf0-\\u0bff' + // Tamil
  '\\u0c00-\\u0c65\\u0c70-\\u0c7f' + // Telugu
  '\\u0c80-\\u0ce5\\u0cf0-\\u0cff' + // Kannada
  '\\u0d00-\\u0d65\\u0d70-\\u0d7f';  // Malayalam
const NAME_BOUNDARY_CLASS = 'A-Za-z' + INDIC_WORD_CLASS;
const LATIN_NAME_TOKEN =
  "(?:(?:Dr|Mr|Mrs|Ms|Miss|Prof|Shri|Smt|Sri|Kumari)\\.|[A-Z]\\.|[A-Z][A-Za-z'-]*)";
const INDIC_NAME_TOKEN = '[' + INDIC_WORD_CLASS + ']{1,32}';
const NAME_TOKEN = '(?:' + LATIN_NAME_TOKEN + '|' + INDIC_NAME_TOKEN + ')';
const ADDRESS_ABBREVIATION =
  "(?:(?:[A-Za-z]\\.){1,4}|" +
  "(?:St|Rd|No|Dr|Mr|Mrs|Ms|Prof|Apt|Ave|Blvd|Ln|Sq|Hwy|Dept|Dist|Dt|" +
  "Jr|Sr|Mt|Ft|Co|Ltd|Inc|Govt)\\.)";
const ADDRESS_WORD =
  '(?:' + ADDRESS_ABBREVIATION + '|' +
  "[A-Za-z](?:[A-Za-z'-]|\\.(?=[A-Za-z])){0,23}[A-Za-z]?)";

export const REGEX_SOURCE = Object.freeze({
  aadhaar: '(?<![A-Za-z0-9])(?<![0-9][ -])[2-9][0-9]{3}(?:-|\\s)?[0-9]{4}(?:-|\\s)?[0-9]{4}(?![A-Za-z0-9])(?![ -]?[0-9])',
  gstin: '(?<![A-Za-z0-9_])[0-9]{2}[A-Za-z]{5}[0-9]{4}[A-Za-z][1-9A-Z][A-Z0-9][A-Za-z0-9](?![A-Za-z0-9_])',
  iec: '(?<![A-Za-z0-9])(?:[0-9]{10}|[A-Za-z]{5}[0-9]{4}[A-Za-z])(?![A-Za-z0-9])',
  pan: '(?<![A-Za-z0-9_])[A-Za-z]{5}[0-9]{4}[A-Za-z](?![A-Za-z0-9_])',
  abha_address: '\\b[A-Za-z0-9._-]{2,64}@(?:[Aa][Bb][Dd][Mm]|[Ss][Bb][Xx]|[Nn][Dd][Hh][Mm])\\b',
  upi: '\\b[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}\\b',
  landline: '(?<![A-Za-z0-9+])(?<![0-9][ -])(?:\\+?91(?:-|\\s)?)?(?:\\([0-9]{2,5}\\)|[0-9]{2,5})(?:-|\\s)[0-9]{3,4}(?:-|\\s)?[0-9]{3,4}(?![A-Za-z0-9])(?![ -]?[0-9])',
  mobile91: '(?<![A-Za-z0-9])\\+91(?:-|\\s)?[6-9](?:(?:-|\\s)?[0-9]){9}(?![A-Za-z0-9])(?![ -]?[0-9])',
  mobile: '(?<![A-Za-z0-9])(?<![0-9][ -])[6-9](?:(?:-|\\s)?[0-9]){9}(?![A-Za-z0-9])(?![ -]?[0-9])',
  abha: '(?<![A-Za-z0-9])(?:[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{2}|[0-9]{2}-[0-9]{4}-[0-9]{4}-[0-9]{4})(?![A-Za-z0-9])(?![ -]?[0-9])',
  ifsc: '(?<![A-Za-z0-9_])[A-Za-z]{4}0[A-Za-z0-9]{6}(?![A-Za-z0-9_])',
  passport: '(?<![A-Za-z0-9])[A-Za-z][0-9]{7}(?![A-Za-z0-9])',
  voter_id: '(?<![A-Za-z0-9])[A-Za-z]{3}[0-9]{7}(?![A-Za-z0-9])',
  driving_licence: '(?<![A-Za-z0-9])[A-Za-z]{2}(?:-|\\s)?[0-9]{2}(?:-|\\s)?[0-9]{4}(?:-|\\s)?[0-9]{7}(?![A-Za-z0-9])',
  cin: '(?<![A-Za-z0-9])[LUlu][0-9]{5}[A-Za-z]{2}[0-9]{4}[A-Za-z]{3}[0-9]{6}(?![A-Za-z0-9])',
  llpin: '(?<![A-Za-z0-9])[A-Za-z]{3}-[0-9]{4}(?![A-Za-z0-9])',
  tan: '(?<![A-Za-z0-9])[A-Za-z]{4}[0-9]{5}[A-Za-z](?![A-Za-z0-9])',
  din: '(?<![A-Za-z0-9])[0-9]{8}(?![A-Za-z0-9])(?![ -]?[0-9])',
  dob: '(?<![0-9A-Za-z])(?:[0-3]?[0-9][/.-][0-1]?[0-9][/.-](?:19|20)[0-9]{2}|(?:19|20)[0-9]{2}[/.-][0-1]?[0-9][/.-][0-3]?[0-9]|[0-3]?[0-9]\\s+[A-Za-z]{3,9},?\\s+(?:19|20)[0-9]{2}|[A-Za-z]{3,9}\\s+[0-3]?[0-9],?\\s+(?:19|20)[0-9]{2})(?![0-9A-Za-z])',
  address:
    '(?<![A-Za-z0-9])' +
    '(?:(?:(?:Flat|House|Plot|Door|Shop|Unit|Apt|Apartment)[ \\t]+)?' +
    '[0-9]{1,4}(?:st|nd|rd|th)?[A-Za-z]?(?:,|\\s)+)?' +
    '(?:' + ADDRESS_WORD + '(?:,|\\s)+){0,5}?' +
    '(?:Road|Rd|Street|St|Lane|Nagar|Colony|Sector|Phase|Block|Village|' +
    'Tehsil|District|Taluk|Apartment|Apartments|Flats?|Building|Marg|' +
    'Chowk|Park|Society|Layout|Extension|Cross|Residency|Heights|' +
    'Enclave|Vihar)' +
    '(?![A-Za-z])' +
    '(?:(?:,|\\s)+(?:' + ADDRESS_WORD + '|' +
    '[0-9]{1,4}(?:st|nd|rd|th)?[A-Za-z]?(?![0-9A-Za-z]))){0,4}',
  pincode: '(?<![A-Za-z0-9])[1-8][0-9]{5}(?![A-Za-z0-9])(?![ -]?[0-9])',
  name:
    '(?<![' + NAME_BOUNDARY_CLASS + '])' +
    NAME_TOKEN + '(?:[ \\t]+' + NAME_TOKEN + '){1,3}' +
    '(?![' + NAME_BOUNDARY_CLASS + '])',
  utr: '(?<![A-Za-z0-9])(?=[A-Za-z0-9]{0,21}[0-9])[A-Za-z0-9]{12,22}(?![A-Za-z0-9])',
  bank: '(?<![A-Za-z0-9])(?<![0-9][ -])[0-9](?:[ -]?[0-9]){8,}(?![A-Za-z0-9])(?![ -]?[0-9])',
});

// Only the address heuristic is case-insensitive (matching Python's inline (?ai));
// all other Indian shapes preserve case so names/PAN/IFSC rules behave identically.
const REGEX_FLAGS = Object.freeze({ address: 'i' });
export const REGEX = Object.freeze(Object.fromEntries(
  Object.entries(REGEX_SOURCE).map(([id, source]) => [id, new RegExp(source, REGEX_FLAGS[id] || '')]),
));

export const CONTEXT_KEYWORDS = Object.freeze({
  bank: ['account', 'a/c', 'acct', 'savings', 'neft', 'imps', 'rtgs', 'ifsc', 'micr', 'bank', 'branch', 'beneficiary', 'deposit'],
  ifsc: ['account', 'a/c', 'acct', 'savings', 'neft', 'imps', 'rtgs', 'ifsc', 'micr', 'bank', 'branch', 'beneficiary', 'deposit'],
  mobile: ['mobile', 'phone', 'contact', 'call', 'whatsapp', 'cell', 'tel'],
  abha: ['abha', 'abdm', 'health id', 'ayushman', 'pmjay', 'pm-jay'],
  pan: ['pan', 'permanent account', 'income tax'],
  passport: ['passport', 'passport number', 'passport no', 'passport no.', 'travel document', 'पासपोर्ट'],
  voter_id: ['voter', 'voter id', 'voter card', 'epic', 'epic number', 'election', 'electoral', 'elector', 'मतदाता', 'मतदाता पहचान'],
  driving_licence: ['driving licence', 'driving license', 'driving licence no', 'driving license no', 'driving licence number', 'driving license number', 'dl', 'dl no', 'sarathi', 'ड्राइविंग लाइसेंस'],
  cin: ['cin', 'corporate identification number', 'corporate identity number', 'company identification number', 'mca', 'registration number'],
  llpin: ['llpin', 'llp', 'llp identification number', 'limited liability partnership', 'mca'],
  tan: ['tan', 'tax deduction', 'tax collected', 'tds', 'tcs', 'withholding'],
  din: ['din', 'director identification number', 'director identification no', 'director id'],
  iec: ['iec', 'import export code', 'importer exporter code', 'importer-exporter code', 'dgft'],
  utr: ['utr', 'unique transaction reference', 'transaction reference', 'transaction ref', 'neft reference', 'rtgs reference', 'rrn', 'bank reference'],
  landline: ['landline', 'tel', 'telephone', 'phone', 'std', 'landline number', 'office number'],
  pincode: ['pin', 'pincode', 'pin code', 'postal code', 'post code', 'zip', 'zip code', 'address', 'pata', 'पता', 'road', 'rd', 'street', 'st', 'lane', 'nagar', 'colony', 'sector', 'phase', 'block', 'village', 'tehsil', 'district', 'taluk', 'apartment', 'apartments', 'flat', 'flats', 'building', 'marg', 'chowk', 'park', 'society', 'layout', 'extension', 'cross', 'residency', 'heights', 'enclave', 'vihar'],
  dob: ['dob', 'd.o.b', 'date of birth', 'birth date', 'birthdate', 'born', 'जन्म', 'जन्म तिथि', 'janm tithi'],
  name: ['name', 'full name', 'customer name', 'patient name', 'employee name', 'naam', 'नाम', 'नाव', 'নাম', 'નામ', 'ਨਾਮ', 'ନାମ', 'பெயர்', 'పేరు', 'ಹೆಸರು', 'പേര്', 'പേര്\u200d', 'mr', 'mrs', 'ms', 'miss', 'dr', 'shri', 'smt', 'sri', 'kumari', 'prof'],
  address: ['address', 'addr', 'residence', 'residential', 'mailing address', 'home address', 'permanent address', 'correspondence address', 'pata', 'पता', 'निवास'],
});

export const NEGATIVE_CONTEXT = Object.freeze({
  bank: ['order', 'order id', 'order_id', 'order number', 'tracking', 'tracking number', 'tracking reference', 'reference', 'timestamp', 'ts', 'epoch', 'sku', 'batch', 'batch identifier', 'lot', 'shipment lot', 'utr', 'ticket'],
  mobile: ['order', 'order id', 'order_id', 'order number', 'tracking', 'tracking number', 'tracking reference', 'reference', 'timestamp', 'ts', 'epoch', 'sku', 'batch', 'lot', 'ticket', 'log'],
  ifsc: ['sku', 'item code', 'product code', 'part number', 'catalog', 'order', 'order id', 'order_id', 'batch'],
  abha: ['batch', 'batch identifier', 'lot', 'reference', 'tracking'],
});

export const CONTEXT_REQUIRED = Object.freeze([
  'din', 'iec', 'utr', 'landline', 'pincode', 'dob', 'name', 'address',
]);

export const DOCUMENTATION_CONTEXT = Object.freeze({
  pan: ['pan format', 'pan example', 'example pan', 'sample pan', 'dummy pan', 'format example', 'training slide'],
});

export const INVALID_FALLBACK_CONTEXT = Object.freeze({
  aadhaar: ['aadhaar', 'adhaar', 'आधार', 'uidai'],
  creditcard: ['card', 'credit card', 'debit card', 'creditcard', 'visa', 'mastercard', 'rupay'],
});

export const PAN_HOLDERS = 'PCHFATBLJG';

export const PLACEHOLDERS = Object.freeze({
  aadhaar: '<AADHAAR>',
  gstin: '<GSTIN>',
  iec: '<IEC>',
  pan: '<PAN>',
  abha_address: '<ABHA_ADDRESS>',
  upi: '<UPI_ID>',
  mobile91: '<PHONE_NUMBER>',
  mobile: '<PHONE_NUMBER>',
  abha: '<ABHA_NUMBER>',
  ifsc: '<IFSC_CODE>',
  passport: '<PASSPORT>',
  voter_id: '<VOTER_ID>',
  driving_licence: '<DRIVING_LICENCE>',
  cin: '<CIN>',
  llpin: '<LLPIN>',
  tan: '<TAN>',
  din: '<DIN>',
  landline: '<LANDLINE>',
  dob: '<DATE_OF_BIRTH>',
  address: '<ADDRESS>',
  pincode: '<PINCODE>',
  name: '<PERSON_NAME>',
  utr: '<UTR>',
  bank: '<BANK_ACCOUNT>',
});
