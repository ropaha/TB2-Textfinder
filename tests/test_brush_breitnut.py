import unittest
from tb2.muster import extract_counter_lines, _glyph_counter_profile

class HistoricalGlyphTests(unittest.TestCase):
    def check_line(self, font, glyphs, stride, marker):
        start = 10
        data = bytearray(start + 343 + len(glyphs) * stride)
        data[:4] = bytes.fromhex("2507cdab")
        data[start - 1] = len(font)
        data[start:start + len(font)] = font
        data[start + 285] = len(glyphs)
        for k, glyph in enumerate(glyphs):
            q = start + 343 + k * stride
            data[q:q+10] = bytes([glyph, marker]) + bytes(5) + b"\x81\x00\x00"
        self.assertEqual(extract_counter_lines(bytes(data)), ([(font.decode("ascii"), glyphs)], []))

    def test_brush(self):
        for marker in (0x80, 0x81, 0x82):
            self.check_line(b"TTF\\BRUSH", b"ABC", 587, marker)

    def test_breitnut(self):
        for marker in (0x84, 0x85):
            self.check_line(b"BREITNUT", b"A\x9aB", 98, marker)

    def test_ek(self):
        self.check_line(b"EK", b"e", 98, 0x81)

    def test_invalid_marker(self):
        self.assertFalse(_glyph_counter_profile(b"A\x82" + bytes(8), 0, "587_fixed_suffix"))
