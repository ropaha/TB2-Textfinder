import unittest
from tb2.muster import extract_counter_lines, _glyph_counter_profile


class BronzePraegnantTests(unittest.TestCase):
    def test_date_punctuation(self):
        font = b"BRONZE\\STRASSACKER\\PR\xc4GNANT"
        glyphs = b"*\xfa1.2.2000"
        data = bytearray(1 + 343 + len(glyphs) * 106)
        data[0] = len(font)
        data[1:1 + len(font)] = font
        data[286] = len(glyphs)
        for i, glyph in enumerate(glyphs):
            q = 344 + i * 106
            data[q] = glyph
            data[q + 1] = 0x81 if glyph == 46 else 0x80
            data[q + 7:q + 10] = b"\x81\xdb\xb6" if glyph == 46 else b"\x81\x00\x00"
        lines, warnings = extract_counter_lines(bytes(data))
        self.assertEqual(lines, [(font.decode("latin-1"), glyphs)])
        self.assertEqual(warnings, [])

    def test_marker_rejected_for_letter(self):
        glyph = b"A\x81" + bytes(5) + b"\x81\xdb\xb6"
        self.assertFalse(_glyph_counter_profile(glyph, 0, "106_period_suffix_dbb6"))
