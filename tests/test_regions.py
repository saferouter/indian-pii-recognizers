"""Positive/negative rules for the US, Singapore and European recognizers.

All identifiers below are synthetic examples or checksum-derived test
values.  These tests cover the validators directly as well as filtering,
context gating, strength and canonicalisation through the unified API.
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "python"))

import saferouter_pii as sp  # noqa: E402
from saferouter_pii.regions.eu.belgium.recognizers import national_register_number_valid  # noqa: E402
from saferouter_pii.regions.eu.finland.recognizers import hetu_valid  # noqa: E402
from saferouter_pii.regions.eu.france.recognizers import nir_valid  # noqa: E402
from saferouter_pii.regions.eu.germany.recognizers import steuer_id_valid  # noqa: E402
from saferouter_pii.regions.eu.italy.recognizers import codice_fiscale_valid  # noqa: E402
from saferouter_pii.regions.eu.netherlands.recognizers import bsn_valid  # noqa: E402
from saferouter_pii.regions.eu.poland.recognizers import pesel_valid  # noqa: E402
from saferouter_pii.regions.eu.portugal.recognizers import nif_valid  # noqa: E402
from saferouter_pii.regions.eu.spain.recognizers import dni_valid, nie_valid  # noqa: E402
from saferouter_pii.regions.eu.sweden.recognizers import personnummer_valid  # noqa: E402
from saferouter_pii.regions.singapore.recognizers import (  # noqa: E402
    nric_valid,
    sg_bank_account_valid,
    sg_passport_valid,
    sg_phone_valid,
    uen_valid,
)
from saferouter_pii.regions.us.recognizers import (  # noqa: E402
    ein_valid,
    itin_valid,
    routing_valid,
    ssn_valid,
    us_bank_account_valid,
    us_dl_valid,
    us_passport_valid,
    us_phone_valid,
)

US = {"countries": ["US"], "include_global": False}
SG = {"countries": ["SG"], "include_global": False}


def EU(country):
    return {"countries": [country], "include_global": False}


def sig(found):
    return [(m["class"], m["validated"], m["strength"], m["canonical"]) for m in found]


class USRecognizersTest(unittest.TestCase):
    def test_ssn_rules_and_context(self):
        for value in ("123-45-6789", "001-45-6789", "123 45 6789", "123456789"):
            self.assertTrue(ssn_valid(value), value)
        for value in (
            "000-45-6789", "666-45-6789", "900-45-6789", "123-00-6789",
            "123-45-0000", "123-45-678", "abcdefghi",
        ):
            self.assertFalse(ssn_valid(value), value)
        self.assertEqual(
            sig(sp.detect("SSN 123-45-6789", US)),
            [("ssn", False, "strong", "123456789")],
        )
        self.assertEqual(sp.detect("123-45-6789", US), [], "SSN needs context")

    def test_itin_and_ein(self):
        self.assertTrue(itin_valid("900-70-1234"))
        self.assertTrue(itin_valid("912 92 1234"))
        for value in ("912-45-1234", "812-70-1234", "912-93-1234", "900-70-123"):
            self.assertFalse(itin_valid(value), value)
        self.assertTrue(ein_valid("12-3456789"))
        self.assertTrue(ein_valid("98-7654321"))
        for value in ("07-3456789", "00-1234567", "123456789"):
            self.assertFalse(ein_valid(value), value)
        self.assertEqual(
            sig(sp.detect("ITIN 900-70-1234", US)),
            [("itin", False, "strong", "900701234")],
        )
        self.assertEqual(
            sig(sp.detect("EIN 98-7654321", US)),
            [("ein", False, "strong", "987654321")],
        )
        self.assertEqual(sp.detect("ITIN 912-93-1234", US), [])
        self.assertEqual(sp.detect("EIN 07-3456789", US), [])

    def test_routing_and_bank_account(self):
        self.assertTrue(routing_valid("021000021"))
        for value in ("021000022", "999999999", "02100002"):
            self.assertFalse(routing_valid(value), value)
        self.assertTrue(us_bank_account_valid("12345678"))
        self.assertTrue(us_bank_account_valid("12345678901234567"))
        for value in ("1234567", "123456789012345678", "1234abcd"):
            self.assertFalse(us_bank_account_valid(value), value)
        self.assertEqual(
            sig(sp.detect("routing 021000021", US)),
            [("us_routing_number", True, "strong", "021000021")],
        )
        self.assertEqual(sp.detect("routing 021000022", US), [])
        self.assertEqual(
            sig(sp.detect("bank account 12345678", US)),
            [("us_bank_account", False, "strong", "12345678")],
        )
        self.assertEqual(sp.detect("order 12345678", US), [])
        self.assertEqual(sp.detect("bank account 1234567", US), [])

    def test_phone_passport_and_drivers_licence(self):
        for value in ("+1 (415) 555-2671", "4155552671", "415 555 2671"):
            self.assertTrue(us_phone_valid(value), value)
        for value in (
            "0155552671", "1155552671", "4150552671", "4151152671",
            "415555267",
        ):
            self.assertFalse(us_phone_valid(value), value)
        self.assertTrue(us_passport_valid("123456789"))
        self.assertTrue(us_passport_valid("C12345678"))
        self.assertTrue(us_passport_valid("c12345678"))
        for value in ("C1234567", "A12345678", "12345678"):
            self.assertFalse(us_passport_valid(value), value)
        for value in ("A1234567", "A12345678901", "A123456789012", "123456789", "12345678"):
            self.assertTrue(us_dl_valid(value), value)
        for value in ("CA1234567", "Z123456", "A1234567890123", "1234567"):
            self.assertFalse(us_dl_valid(value), value)
        self.assertEqual(
            sig(sp.detect("call +1 (415) 555-2671", US)),
            [("us_phone", False, "strong", "4155552671")],
        )
        self.assertEqual(
            sig(sp.detect("call 415 555 2671", US)),
            [("us_phone", False, "strong", "4155552671")],
        )
        self.assertEqual(sp.detect("order 4155552671", US), [])
        self.assertEqual(sp.detect("call +1 (015) 555-2671", US), [])
        self.assertEqual(
            sig(sp.detect("US passport C12345678", US)),
            [("us_passport", False, "strong", "C12345678")],
        )
        self.assertEqual(sp.detect("passport 12345678", US), [])
        self.assertEqual(
            sig(sp.detect("driver license A1234567", US)),
            [("us_drivers_license", False, "strong", "A1234567")],
        )
        self.assertEqual(
            sig(sp.detect("driver license 12345678", US)),
            [("us_drivers_license", False, "strong", "12345678")],
        )
        self.assertEqual(sp.detect("driver license CA1234567", US), [])


class SingaporeRecognizersTest(unittest.TestCase):
    def test_nric_fin_and_uen_checksums(self):
        for value in ("S6859080I", "T1680536F", "F5221211K", "M9612050P"):
            self.assertTrue(nric_valid(value), value)
        for value in (
            "S6859080J", "F5221211X", "S685908", "X1234567A", "S0000000A",
        ):
            self.assertFalse(nric_valid(value), value)
        self.assertTrue(uen_valid("00192200M"))
        self.assertTrue(uen_valid("197401143C"))
        self.assertTrue(uen_valid("S16FC0121D"))
        self.assertTrue(uen_valid("T01FC6132D"))
        for value in ("00192200N", "197401143X", "S16FC0121X", "T01FC6132X", "R12ZZ3456X"):
            self.assertFalse(uen_valid(value), value)
        self.assertEqual(
            sig(sp.detect("NRIC S6859080I", SG)),
            [("nric", True, "strong", "S6859080I")],
        )
        self.assertEqual(
            sig(sp.detect("NRIC s6859080i", SG)),
            [("nric", True, "strong", "S6859080I")],
        )
        self.assertEqual(
            sig(sp.detect("FIN M9612050P", SG)),
            [("fin", True, "strong", "M9612050P")],
        )
        self.assertEqual(
            sig(sp.detect("UEN 197401143C", SG)),
            [("uen", True, "strong", "197401143C")],
        )
        self.assertEqual(
            sig(sp.detect("UEN s16fc0121d", SG)),
            [("uen", True, "strong", "S16FC0121D")],
        )
        self.assertEqual(sp.detect("NRIC S6859080J", SG), [])
        self.assertEqual(sp.detect("UEN 00192200N", SG), [])

    def test_phone_passport_and_bank_account(self):
        for value in ("+65 8123 4567", "6123 4567", "81234567"):
            self.assertTrue(sg_phone_valid(value), value)
        for value in ("+65 5123 4567", "71234567", "8123 456"):
            self.assertFalse(sg_phone_valid(value), value)
        self.assertTrue(sg_passport_valid("E1234567A"))
        self.assertTrue(sg_passport_valid("K1234567A"))
        self.assertTrue(sg_passport_valid("e1234567a"))
        for value in ("E1234567", "S1234567A", "E12345678"):
            self.assertFalse(sg_passport_valid(value), value)
        for value in ("123456789", "123456789012"):
            self.assertTrue(sg_bank_account_valid(value), value)
        for value in ("12345678", "1234567890123", "12345678a"):
            self.assertFalse(sg_bank_account_valid(value), value)
        self.assertEqual(
            sig(sp.detect("call +65 8123 4567", SG)),
            [("sg_phone", False, "strong", "81234567")],
        )
        self.assertEqual(
            sig(sp.detect("call 8123 4567", SG)),
            [("sg_phone", False, "strong", "81234567")],
        )
        self.assertEqual(sp.detect("8123 4567", SG), [])
        self.assertEqual(sp.detect("order 81234567", SG), [])
        self.assertEqual(sp.detect("call +65 5123 4567", SG), [])
        self.assertEqual(
            sig(sp.detect("SG passport K1234567A", SG)),
            [("sg_passport", False, "strong", "K1234567A")],
        )
        self.assertEqual(sp.detect("SG passport E1234567", SG), [])
        self.assertEqual(
            sig(sp.detect("bank account 123456789012", SG)),
            [("sg_bank_account", False, "strong", "123456789012")],
        )
        self.assertEqual(sp.detect("bank account 12345678", SG), [])
        self.assertEqual(sp.detect("order 1234567890", SG), [])


class EuropeanRecognizersTest(unittest.TestCase):
    def test_germany_france_italy(self):
        self.assertTrue(steuer_id_valid("86095742719"))
        self.assertTrue(steuer_id_valid("86 095 742 719"))
        for value in ("86095742710", "02476291358", "8609574271"):
            self.assertFalse(steuer_id_valid(value), value)
        self.assertEqual(
            sig(sp.detect("Steuer-ID 86 095 742 719", EU("DE"))),
            [("steuer_id", True, "strong", "86095742719")],
        )
        self.assertEqual(sp.detect("Steuer-ID 86095742710", EU("DE")), [])

        self.assertTrue(nir_valid("121127713123250"))
        self.assertTrue(nir_valid("278112B05000286"))
        self.assertTrue(nir_valid("1211277131232 50"))
        for value in ("121127713123251", "121137713123250", "12112771312325"):
            self.assertFalse(nir_valid(value), value)
        self.assertEqual(
            sig(sp.detect("NIR 1211277131232 50", EU("FR"))),
            [("nir", True, "strong", "121127713123250")],
        )
        self.assertEqual(
            sig(sp.detect("NIR 278112B05000286", EU("FR"))),
            [("nir", True, "strong", "278112B05000286")],
        )
        self.assertEqual(sp.detect("NIR 121127713123251", EU("FR")), [])

        self.assertTrue(codice_fiscale_valid("RSSMRA85T10A562S"))
        for value in ("RSSMRA85T10A562T", "RSSMRA85T10A56", "RSSMRA85T10A5621"):
            self.assertFalse(codice_fiscale_valid(value), value)
        self.assertEqual(
            sig(sp.detect("Codice Fiscale rssmra85t10a562s", EU("IT"))),
            [("codice_fiscale", True, "strong", "RSSMRA85T10A562S")],
        )
        self.assertEqual(sp.detect("Codice Fiscale RSSMRA85T10A562T", EU("IT")), [])

    def test_spain_netherlands_and_poland(self):
        self.assertTrue(dni_valid("12345678Z"))
        self.assertTrue(dni_valid("00000000T"))
        for value in ("12345678A", "1234567Z", "00000000A"):
            self.assertFalse(dni_valid(value), value)
        self.assertTrue(nie_valid("X1234567L"))
        self.assertTrue(nie_valid("Z1234567R"))
        for value in ("X1234567X", "A1234567L", "X123456L"):
            self.assertFalse(nie_valid(value), value)
        self.assertEqual(
            sig(sp.detect("DNI 12345678Z", EU("ES"))),
            [("dni", True, "strong", "12345678Z")],
        )
        self.assertEqual(
            sig(sp.detect("NIE X1234567L", EU("ES"))),
            [("nie", True, "strong", "X1234567L")],
        )
        self.assertEqual(
            sig(sp.detect("DNI 12345678z", EU("ES"))),
            [("dni", True, "strong", "12345678Z")],
        )
        self.assertEqual(sp.detect("DNI 12345678A", EU("ES")), [])
        self.assertEqual(sp.detect("NIE X1234567X", EU("ES")), [])

        self.assertTrue(bsn_valid("123456782"))
        self.assertTrue(bsn_valid("111222333"))
        for value in ("123456789", "000000000", "12345678"):
            self.assertFalse(bsn_valid(value), value)
        self.assertEqual(
            sig(sp.detect("BSN 111222333", EU("NL"))),
            [("bsn", True, "strong", "111222333")],
        )
        self.assertEqual(sp.detect("BSN 123456789", EU("NL")), [])

        self.assertTrue(pesel_valid("44051401359"))
        self.assertTrue(pesel_valid("02070803628"))
        for value in ("44051401358", "00000000000", "4405140135"):
            self.assertFalse(pesel_valid(value), value)
        self.assertEqual(
            sig(sp.detect("PESEL 02070803628", EU("PL"))),
            [("pesel", True, "strong", "02070803628")],
        )
        self.assertEqual(sp.detect("PESEL 44051401358", EU("PL")), [])

    def test_finland_portugal_belgium_sweden(self):
        self.assertTrue(hetu_valid("131052-308T"))
        self.assertTrue(hetu_valid("010101-0101"))
        for value in ("131052-308U", "310252-308T", "131052308T"):
            self.assertFalse(hetu_valid(value), value)
        self.assertEqual(
            sig(sp.detect("HETU 131052-308T", EU("FI"))),
            [("hetu", True, "strong", "131052-308T")],
        )
        self.assertEqual(sp.detect("HETU 131052-308U", EU("FI")), [])

        self.assertTrue(nif_valid("123456789"))
        self.assertTrue(nif_valid("501964843"))
        for value in ("123456780", "000000000", "12345678"):
            self.assertFalse(nif_valid(value), value)
        self.assertEqual(
            sig(sp.detect("NIF 501964843", EU("PT"))),
            [("nif", True, "strong", "501964843")],
        )
        self.assertEqual(sp.detect("NIF 123456780", EU("PT")), [])

        self.assertTrue(national_register_number_valid("85073003328"))
        for value in ("85073003329", "8507300332", "00000000000"):
            self.assertFalse(national_register_number_valid(value), value)
        self.assertEqual(
            sig(sp.detect("National Register Number 85073003328", EU("BE"))),
            [("national_register_number", True, "strong", "85073003328")],
        )
        self.assertEqual(
            sp.detect("National Register Number 85073003329", EU("BE")), []
        )

        self.assertTrue(personnummer_valid("850510-1009"))
        self.assertTrue(personnummer_valid("19850510-1009"))
        self.assertTrue(personnummer_valid("850510+1009"))
        for value in ("850510-1008", "20010510-1009", "8505101009"):
            self.assertFalse(personnummer_valid(value), value)
        self.assertEqual(
            sig(sp.detect("Personnummer 850510-1009", EU("SE"))),
            [("personnummer", True, "strong", "8505101009")],
        )
        self.assertEqual(sp.detect("Personnummer 850510-1008", EU("SE")), [])

    def test_eu_aggregate_and_country_isolation(self):
        self.assertEqual(
            len(sp.get_recognizers(regions=["EU"], include_global=False)), 11
        )
        with self.assertRaises(ValueError):
            sp.get_recognizers(countries=["EU"])
        self.assertEqual(
            sp.detect("Steuer-ID 86095742719", EU("FR")), [],
            "a German identifier must not match the French module",
        )
        found = sp.detect(
            "Steuer-ID 86095742719 DNI 12345678Z",
            {"regions": ["EU"], "include_global": False},
        )
        self.assertEqual([m["class"] for m in found], ["steuer_id", "dni"])


if __name__ == "__main__":
    unittest.main()
