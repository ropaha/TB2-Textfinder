import unittest
from tb2.fonts import inspect_font


def fixture(chars=b"ABP", variants=b"\x02P1\x00\x02B1\x01", marker=3):
    data = bytearray(0x3627)
    data[:13] = b"@SIGNUM FONT "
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
