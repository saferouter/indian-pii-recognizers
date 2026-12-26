// Positive/negative rules for the US, Singapore and European recognizers.
// Mirrors tests/test_regions.py; all identifiers are synthetic examples or
// checksum-derived values.
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  canonicalize,
  detect,
  getRecognizers,
} from './index.js';
import {
  einValid,
  itinValid,
  routingValid,
  ssnValid,
  usBankAccountValid,
  usDlValid,
  usPassportValid,
  usPhoneValid,
} from './regions/us/index.js';
import {
  nricValid,
  sgBankAccountValid,
  sgPassportValid,
  sgPhoneValid,
  uenValid,
} from './regions/singapore/index.js';
import { steuerIdValid } from './regions/eu/germany/recognizers.js';
import { nirValid } from './regions/eu/france/recognizers.js';
import { codiceFiscaleValid } from './regions/eu/italy/recognizers.js';
import { dniValid, nieValid } from './regions/eu/spain/recognizers.js';
import { bsnValid } from './regions/eu/netherlands/recognizers.js';
import { peselValid } from './regions/eu/poland/recognizers.js';
import { hetuValid } from './regions/eu/finland/recognizers.js';
import { nifValid } from './regions/eu/portugal/recognizers.js';
import { nationalRegisterNumberValid } from './regions/eu/belgium/recognizers.js';
import { personnummerValid } from './regions/eu/sweden/recognizers.js';

const US = { countries: ['US'], includeGlobal: false };
const SG = { countries: ['SG'], includeGlobal: false };
const EU = (country) => ({ countries: [country], includeGlobal: false });
const sig = (found) => found.map((m) => [m.class, m.validated, m.strength, m.canonical]);

test('US: SSN structural rules and context', () => {
  for (const value of ['123-45-6789', '001-45-6789', '123 45 6789', '123456789']) {
    assert.equal(ssnValid(value), true, value);
  }
  for (const value of [
    '000-45-6789', '666-45-6789', '900-45-6789', '123-00-6789',
    '123-45-0000', '123-45-678', 'abcdefghi',
  ]) {
    assert.equal(ssnValid(value), false, value);
  }
  assert.deepEqual(sig(detect('SSN 123-45-6789', US)), [['ssn', false, 'strong', '123456789']]);
  assert.deepEqual(detect('123-45-6789', US), [], 'SSN needs context');
});

test('US: ITIN and EIN structural rules, context and checksum flags', () => {
  assert.equal(itinValid('900-70-1234'), true);
  assert.equal(itinValid('912 92 1234'), true);
  for (const value of ['912-45-1234', '812-70-1234', '912-93-1234', '900-70-123']) {
    assert.equal(itinValid(value), false, value);
  }
  assert.equal(einValid('12-3456789'), true);
  assert.equal(einValid('98-7654321'), true);
  for (const value of ['07-3456789', '00-1234567', '123456789']) {
    assert.equal(einValid(value), false, value);
  }
  assert.deepEqual(sig(detect('ITIN 900-70-1234', US)), [['itin', false, 'strong', '900701234']]);
  assert.deepEqual(sig(detect('EIN 98-7654321', US)), [['ein', false, 'strong', '987654321']]);
  assert.deepEqual(detect('ITIN 912-93-1234', US), []);
  assert.deepEqual(detect('EIN 07-3456789', US), []);
});

test('US: routing number checksum and bank account context', () => {
  assert.equal(routingValid('021000021'), true);
  for (const value of ['021000022', '999999999', '02100002']) {
    assert.equal(routingValid(value), false, value);
  }
  assert.equal(usBankAccountValid('12345678'), true);
  assert.equal(usBankAccountValid('12345678901234567'), true);
  for (const value of ['1234567', '123456789012345678', '1234abcd']) {
    assert.equal(usBankAccountValid(value), false, value);
  }
  assert.deepEqual(sig(detect('routing 021000021', US)), [['us_routing_number', true, 'strong', '021000021']]);
  assert.deepEqual(detect('routing 021000022', US), []);
  assert.deepEqual(sig(detect('bank account 12345678', US)), [['us_bank_account', false, 'strong', '12345678']]);
  assert.deepEqual(detect('order 12345678', US), []);
  assert.deepEqual(detect('bank account 1234567', US), []);
});

test('US: phone, passport and driver licence rules', () => {
  for (const value of ['+1 (415) 555-2671', '4155552671', '415 555 2671']) {
    assert.equal(usPhoneValid(value), true, value);
  }
  for (const value of ['0155552671', '1155552671', '4150552671', '4151152671', '415555267']) {
    assert.equal(usPhoneValid(value), false, value);
  }
  assert.equal(usPassportValid('123456789'), true);
  assert.equal(usPassportValid('C12345678'), true);
  assert.equal(usPassportValid('c12345678'), true);
  for (const value of ['C1234567', 'A12345678', '12345678']) {
    assert.equal(usPassportValid(value), false, value);
  }
  for (const value of ['A1234567', 'A12345678901', 'A123456789012', '123456789', '12345678']) {
    assert.equal(usDlValid(value), true, value);
  }
  for (const value of ['CA1234567', 'Z123456', 'A1234567890123', '1234567']) {
    assert.equal(usDlValid(value), false, value);
  }
  assert.deepEqual(sig(detect('call +1 (415) 555-2671', US)), [['us_phone', false, 'strong', '4155552671']]);
  assert.deepEqual(sig(detect('call 415 555 2671', US)), [['us_phone', false, 'strong', '4155552671']]);
  assert.deepEqual(detect('order 4155552671', US), []);
  assert.deepEqual(detect('call +1 (015) 555-2671', US), []);
  assert.deepEqual(sig(detect('US passport C12345678', US)), [['us_passport', false, 'strong', 'C12345678']]);
  assert.deepEqual(detect('passport 12345678', US), []);
  assert.deepEqual(sig(detect('driver license A1234567', US)), [['us_drivers_license', false, 'strong', 'A1234567']]);
  assert.deepEqual(sig(detect('driver license 12345678', US)), [['us_drivers_license', false, 'strong', '12345678']]);
  assert.deepEqual(detect('driver license CA1234567', US), []);
});

test('SG: NRIC/FIN and UEN checksums', () => {
  for (const value of ['S6859080I', 'T1680536F', 'F5221211K', 'M9612050P']) {
    assert.equal(nricValid(value), true, value);
  }
  for (const value of ['S6859080J', 'F5221211X', 'S685908', 'X1234567A', 'S0000000A']) {
    assert.equal(nricValid(value), false, value);
  }
  assert.equal(uenValid('00192200M'), true);
  assert.equal(uenValid('197401143C'), true);
  assert.equal(uenValid('S16FC0121D'), true);
  assert.equal(uenValid('T01FC6132D'), true);
  for (const value of ['00192200N', '197401143X', 'S16FC0121X', 'T01FC6132X', 'R12ZZ3456X']) {
    assert.equal(uenValid(value), false, value);
  }
  assert.deepEqual(sig(detect('NRIC S6859080I', SG)), [['nric', true, 'strong', 'S6859080I']]);
  assert.deepEqual(sig(detect('NRIC s6859080i', SG)), [['nric', true, 'strong', 'S6859080I']]);
  assert.deepEqual(sig(detect('FIN M9612050P', SG)), [['fin', true, 'strong', 'M9612050P']]);
  assert.deepEqual(sig(detect('UEN 197401143C', SG)), [['uen', true, 'strong', '197401143C']]);
  assert.deepEqual(sig(detect('UEN s16fc0121d', SG)), [['uen', true, 'strong', 'S16FC0121D']]);
  assert.deepEqual(detect('NRIC S6859080J', SG), []);
  assert.deepEqual(detect('UEN 00192200N', SG), []);
});

test('SG: phone, passport and bank account rules', () => {
  for (const value of ['+65 8123 4567', '6123 4567', '81234567']) {
    assert.equal(sgPhoneValid(value), true, value);
  }
  for (const value of ['+65 5123 4567', '71234567', '8123 456']) {
    assert.equal(sgPhoneValid(value), false, value);
  }
  assert.equal(sgPassportValid('E1234567A'), true);
  assert.equal(sgPassportValid('K1234567A'), true);
  assert.equal(sgPassportValid('e1234567a'), true);
  for (const value of ['E1234567', 'S1234567A', 'E12345678']) {
    assert.equal(sgPassportValid(value), false, value);
  }
  for (const value of ['123456789', '123456789012']) {
    assert.equal(sgBankAccountValid(value), true, value);
  }
  for (const value of ['12345678', '1234567890123', '12345678a']) {
    assert.equal(sgBankAccountValid(value), false, value);
  }
  assert.deepEqual(sig(detect('call +65 8123 4567', SG)), [['sg_phone', false, 'strong', '81234567']]);
  assert.deepEqual(sig(detect('call 8123 4567', SG)), [['sg_phone', false, 'strong', '81234567']]);
  assert.deepEqual(detect('8123 4567', SG), []);
  assert.deepEqual(detect('order 81234567', SG), []);
  assert.deepEqual(detect('call +65 5123 4567', SG), []);
  assert.deepEqual(sig(detect('SG passport K1234567A', SG)), [['sg_passport', false, 'strong', 'K1234567A']]);
  assert.deepEqual(detect('SG passport E1234567', SG), []);
  assert.deepEqual(sig(detect('bank account 123456789012', SG)), [['sg_bank_account', false, 'strong', '123456789012']]);
  assert.deepEqual(detect('bank account 12345678', SG), []);
  assert.deepEqual(detect('order 1234567890', SG), []);
});

test('EU: Germany, France and Italy validators and filters', () => {
  assert.equal(steuerIdValid('86095742719'), true);
  assert.equal(steuerIdValid('86 095 742 719'), true);
  for (const value of ['86095742710', '02476291358', '8609574271']) {
    assert.equal(steuerIdValid(value), false, value);
  }
  assert.deepEqual(sig(detect('Steuer-ID 86 095 742 719', EU('DE'))), [['steuer_id', true, 'strong', '86095742719']]);
  assert.deepEqual(detect('Steuer-ID 86095742710', EU('DE')), []);

  assert.equal(nirValid('121127713123250'), true);
  assert.equal(nirValid('278112B05000286'), true);
  assert.equal(nirValid('1211277131232 50'), true);
  for (const value of ['121127713123251', '121137713123250', '12112771312325']) {
    assert.equal(nirValid(value), false, value);
  }
  assert.deepEqual(sig(detect('NIR 1211277131232 50', EU('FR'))), [['nir', true, 'strong', '121127713123250']]);
  assert.deepEqual(sig(detect('NIR 278112B05000286', EU('FR'))), [['nir', true, 'strong', '278112B05000286']]);
  assert.deepEqual(detect('NIR 121127713123251', EU('FR')), []);

  assert.equal(codiceFiscaleValid('RSSMRA85T10A562S'), true);
  for (const value of ['RSSMRA85T10A562T', 'RSSMRA85T10A56', 'RSSMRA85T10A5621']) {
    assert.equal(codiceFiscaleValid(value), false, value);
  }
  assert.deepEqual(sig(detect('Codice Fiscale rssmra85t10a562s', EU('IT'))), [['codice_fiscale', true, 'strong', 'RSSMRA85T10A562S']]);
  assert.deepEqual(detect('Codice Fiscale RSSMRA85T10A562T', EU('IT')), []);
});

test('EU: Spain, Netherlands and Poland validators and filters', () => {
  assert.equal(dniValid('12345678Z'), true);
  assert.equal(dniValid('00000000T'), true);
  for (const value of ['12345678A', '1234567Z', '00000000A']) {
    assert.equal(dniValid(value), false, value);
  }
  assert.equal(nieValid('X1234567L'), true);
  assert.equal(nieValid('Z1234567R'), true);
  for (const value of ['X1234567X', 'A1234567L', 'X123456L']) {
    assert.equal(nieValid(value), false, value);
  }
  assert.deepEqual(sig(detect('DNI 12345678Z', EU('ES'))), [['dni', true, 'strong', '12345678Z']]);
  assert.deepEqual(sig(detect('NIE X1234567L', EU('ES'))), [['nie', true, 'strong', 'X1234567L']]);
  assert.deepEqual(sig(detect('DNI 12345678z', EU('ES'))), [['dni', true, 'strong', '12345678Z']]);
  assert.deepEqual(detect('DNI 12345678A', EU('ES')), []);
  assert.deepEqual(detect('NIE X1234567X', EU('ES')), []);

  assert.equal(bsnValid('123456782'), true);
  assert.equal(bsnValid('111222333'), true);
  for (const value of ['123456789', '000000000', '12345678']) {
    assert.equal(bsnValid(value), false, value);
  }
  assert.deepEqual(sig(detect('BSN 111222333', EU('NL'))), [['bsn', true, 'strong', '111222333']]);
  assert.deepEqual(detect('BSN 123456789', EU('NL')), []);

  assert.equal(peselValid('44051401359'), true);
  assert.equal(peselValid('02070803628'), true);
  for (const value of ['44051401358', '00000000000', '4405140135']) {
    assert.equal(peselValid(value), false, value);
  }
  assert.deepEqual(sig(detect('PESEL 02070803628', EU('PL'))), [['pesel', true, 'strong', '02070803628']]);
  assert.deepEqual(detect('PESEL 44051401358', EU('PL')), []);
});

test('EU: Finland, Portugal, Belgium and Sweden validators and filters', () => {
  assert.equal(hetuValid('131052-308T'), true);
  assert.equal(hetuValid('010101-0101'), true);
  for (const value of ['131052-308U', '310252-308T', '131052308T']) {
    assert.equal(hetuValid(value), false, value);
  }
  assert.deepEqual(sig(detect('HETU 131052-308T', EU('FI'))), [['hetu', true, 'strong', '131052-308T']]);
  assert.deepEqual(detect('HETU 131052-308U', EU('FI')), []);

  assert.equal(nifValid('123456789'), true);
  assert.equal(nifValid('501964843'), true);
  for (const value of ['123456780', '000000000', '12345678']) {
    assert.equal(nifValid(value), false, value);
  }
  assert.deepEqual(sig(detect('NIF 501964843', EU('PT'))), [['nif', true, 'strong', '501964843']]);
  assert.deepEqual(detect('NIF 123456780', EU('PT')), []);

  assert.equal(nationalRegisterNumberValid('85073003328'), true);
  for (const value of ['85073003329', '8507300332', '00000000000']) {
    assert.equal(nationalRegisterNumberValid(value), false, value);
  }
  assert.deepEqual(sig(detect('National Register Number 85073003328', EU('BE'))), [['national_register_number', true, 'strong', '85073003328']]);
  assert.deepEqual(detect('National Register Number 85073003329', EU('BE')), []);

  assert.equal(personnummerValid('850510-1009'), true);
  assert.equal(personnummerValid('19850510-1009'), true);
  assert.equal(personnummerValid('850510+1009'), true);
  for (const value of ['850510-1008', '20010510-1009', '8505101009']) {
    assert.equal(personnummerValid(value), false, value);
  }
  assert.deepEqual(sig(detect('Personnummer 850510-1009', EU('SE'))), [['personnummer', true, 'strong', '8505101009']]);
  assert.deepEqual(detect('Personnummer 850510-1008', EU('SE')), []);
  assert.equal(canonicalize('personnummer', '19850510-1009'), '198505101009');
});

test('EU: aggregate selection and country isolation', () => {
  assert.equal(getRecognizers({ regions: ['EU'], includeGlobal: false }).length, 11);
  assert.throws(() => getRecognizers({ countries: ['EU'] }), /unknown country/);
  assert.deepEqual(
    detect('Steuer-ID 86095742719', EU('FR')), [],
    'a German identifier must not match the French module'
  );
  const found = detect('Steuer-ID 86095742719 DNI 12345678Z', {
    regions: ['EU'], includeGlobal: false,
  });
  assert.deepEqual(found.map((m) => m.class), ['steuer_id', 'dni']);
});
