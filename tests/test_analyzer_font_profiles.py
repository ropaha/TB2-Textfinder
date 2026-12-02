import unittest
from tb2.muster import extract_counter_lines

class AnalyzerFontProfiles(unittest.TestCase):
    def fixture(self, font, glyphs, marker, header="1411cdab"):
        start = 10
        data = bytearray(start + 343 + len(glyphs) * 106)
        data[:4] = bytes.fromhex(header)
        data[start-1] = len(font)
        data[start:start+len(font)] = font
        data[start+285] = len(glyphs)
        for k, glyph in enumerate(glyphs):
            q = start + 343 + k * 106
            data[q:q+10] = bytes([glyph, marker]) + bytes(5) + b"\x81\x00\x00"
        return data

    def test_profiles(self):
        for font, glyphs, marker, header in (
            (b"ZUSATZSCHRIFTEN\\CLASSICA BOLD", b"AB\xfaCD", 0x81, "1411cdab"),
            (b"BRONZE\\STRASSACKER\\SCHWERE BLOCK HELL DUNKEL", b"ABC", 0x80, "1411cdab"),
            (b"BRONZE\\STRASSACKER\\RUSTIKAL", b"4", 0x82, "1411cdab"),
            (b"PAPE", b"R", 0x83, "5408cdab"),
            (b"GROTESK1", b"61", 0x7d, "1411cdab"),
        ):
            with self.subTest(font=font):
                data = self.fixture(font, glyphs, marker, header)
                self.assertEqual(extract_counter_lines(bytes(data)), ([(font.decode(), glyphs)], []))
                self.assertEqual(extract_counter_lines(bytes(data[4:]), file_header=bytes(data[:4])), ([(font.decode(), glyphs)], []))

    def test_single_wrong_marker(self):
        data = self.fixture(b"PAPE", b"R", 0x82, "5408cdab")
        self.assertEqual(extract_counter_lines(bytes(data))[0], [])

    def test_single_wrong_version(self):
        data = self.fixture(b"PAPE", b"R", 0x83)
        self.assertEqual(extract_counter_lines(bytes(data))[0], [])
