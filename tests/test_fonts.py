import unittest
from tb2.fonts import inspect_font


def fixture(chars=b"ABP", variants=b"\x02P1\x00\x02B1\x01", marker=3):
    data = bytearray(0x3627)
    header = b'@SIGNUM FONT "USER" Copyright (c) 1990, ZSS GmbH'
    data[:len(header)] = header
    data[0x79] = len(chars)
    data[0x7A:0x7A + len(chars)] = chars
    data[0x358C:0x3590] = (0x3627).to_bytes(4, "little")
    data[0x3590:0x3594] = len(data).to_bytes(4, "little")
    data[0x359C] = marker
    data[0x359D:0x359D + len(variants)] = variants
    return bytes(data)


class FontTests(unittest.TestCase):
    def test_variants(self):
        data = fixture()
        result = inspect_font(data, len(data))
        self.assertEqual(result["characters"], "ABP")
        self.assertEqual(result["variants"], {"P": 1, "B": 1})
        self.assertEqual(result["glyph_count"], 5)

    def test_no_variants(self):
        data = fixture(marker=1, variants=b"")
        self.assertEqual(inspect_font(data, len(data))["variant_count"], 0)

    def test_unknown(self):
        self.assertIsNone(inspect_font(b"abc", 3)["character_count"])
        data = fixture(variants=b"\x02Z1\x00")
        self.assertIsNone(inspect_font(data, len(data))["variant_count"])

    def test_multiple_variants(self):
        data = fixture(variants=b"\x02A1\x00\x02A2\x01")
        self.assertEqual(inspect_font(data, len(data))["variants"], {"A": 2})

    def test_header_metadata(self):
        data = fixture()
        result = inspect_font(data, len(data))
        self.assertEqual(result["internal_name"], "USER")
        self.assertEqual(result["copyright_year"], 1990)
        self.assertEqual(result["font_origin"], "customer_candidate")
        licensed = bytearray(data)
        header = b'\x07NoCoFNT\x00ONT "EVA4" Copy\x00\x00\x00\x00t (c) 1990, ZSS GmbH'
        licensed[:80] = header.ljust(80, b"\x00")
        result = inspect_font(bytes(licensed), len(licensed))
        self.assertEqual(result["header"], "NoCoFNT")
        self.assertEqual(result["internal_name"], "EVA4")
        self.assertEqual(result["copyright_year"], 1990)
        self.assertEqual(result["font_origin"], "unknown")
        self.assertIsNone(inspect_font(b"abc", 3)["internal_name"])

    def test_type1_header_and_alternate_size(self):
        data = bytearray(fixture(chars=b"\x15ABP"))
        header = b"PSIGNUM FONT ( ARNOLDBOECKLIN NORMAL ) Type1 Converter"
        data[:80] = header.ljust(80, b"\x00")
        data[0x3590:0x3594] = (len(data) - 32).to_bytes(4, "little")
        data[0x3598:0x359C] = len(data).to_bytes(4, "little")
        result = inspect_font(bytes(data), len(data))
        self.assertEqual(result["header"], "PSIGNUM")
        self.assertEqual(result["internal_name"], "ARNOLDBOECKLIN NORMAL")
        self.assertEqual(result["characters"], "§ABP")
        self.assertEqual(result["character_codes"], [21, 65, 66, 80])
        self.assertEqual(result["variant_count"], 2)

    def test_other_header_and_structure(self):
        data = bytearray(fixture())
        data[0] = ord("0")
        data[0x358C:0x3590] = (0x3625).to_bytes(4, "little")
        self.assertEqual(inspect_font(bytes(data), len(data))["status"], "experimental")
        self.assertEqual(inspect_font(bytes(data), len(data) + 1)["status"], "unknown")
        data[0x7A] = 1
        self.assertEqual(inspect_font(bytes(data), len(data))["status"], "unknown")

    def test_windows_variant_codes_and_sparse_indices(self):
        data = fixture(chars=b"A\x8e", variants=b"\x02\xc41\x00\x02\xc42\x02")
        result = inspect_font(data, len(data))
        self.assertEqual(result["variants"], {"Ä": 2})
        self.assertEqual(result["variant_entries"][1],
                         {"character": "Ä", "number": 2, "code": 196, "index": 2})
        self.assertEqual(result["variant_scope"], "stored_entries")

    def test_duplicate_indices_and_labels(self):
        for entries in (b"\x02A1\x00\x02B1\x00", b"\x02A1\x00\x02A1\x01"):
            data = fixture(variants=entries)
            self.assertIsNone(inspect_font(data, len(data))["variant_count"])

    def test_unloaded_font(self):
        data = b"\x1fFONT-TABELLE NICHT GELADEN !!!!"
        result = inspect_font(data, len(data))
        self.assertEqual(result["status"], "invalid")
        self.assertEqual(result["reason"], "font_table_not_loaded")

    def test_dos_variants(self):
        data = fixture(chars=b"A\x8e", variants=b"\x02\x8e1\x00", marker=2)
        result = inspect_font(data, len(data))
        self.assertEqual(result["variants"], {"Ä": 1})
        self.assertEqual(result["variant_encoding"], "cp850")

    def test_unassigned_variant(self):
        data = fixture(chars=b"+s", variants=b"\x02\xaf1\x00\x02+1\x01\x02s1\x02", marker=4)
        result = inspect_font(data, len(data))
        self.assertEqual(result["stored_variant_count"], 3)
        self.assertEqual(result["variant_count"], 2)
        self.assertEqual(result["variant_status"], "partial")
        self.assertEqual(result["unassigned_variant_entries"], [{"code": 175, "number": 1, "index": 0}])

    def test_ambiguous_encoding(self):
        data = fixture(chars="Ä─".encode("cp850"), variants=b"\x02\xc41\x00", marker=2)
        result = inspect_font(data, len(data))
        self.assertEqual(result["variant_encoding"], "ambiguous")
        self.assertIsNone(result["variant_count"])
