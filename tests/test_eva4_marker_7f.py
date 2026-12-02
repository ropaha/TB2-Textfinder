import unittest
from tb2.muster import extract_counter_lines


class Eva4MarkerTests(unittest.TestCase):
    def test_count_bounded_eva4_marker_7f(self):
        self.check_font(b"EVA4NEU", 4, "EVA4")

    def test_count_bounded_kaptalis_marker_7f(self):
        self.check_font(b"KAPTALIS", 8, "KAPTALIS")

    def check_font(self, raw, length, expected):
        glyphs = b"ABC\xfa123"
        data = bytearray(1 + 343 + len(glyphs) * 106)
        data[0] = length
        data[1:1 + len(raw)] = raw
        data[1 + 285] = len(glyphs)
        for i, glyph in enumerate(glyphs):
            q = 1 + 343 + i * 106
            data[q] = glyph
            data[q + 1] = 0x7F
            data[q + 7:q + 10] = b"\x81\x00\x00"
        lines, warnings = extract_counter_lines(bytes(data))
        self.assertEqual(lines, [(expected, glyphs)])
        self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
