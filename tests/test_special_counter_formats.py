import unittest

from tb2.muster import extract_counter_lines


class SpecialFormatTests(unittest.TestCase):
    def test_confirmed_profiles(self):
        cases = (
            (b"EVA2NEU", 98, [(0x80, "810000"), (0x81, "819224")]),
            (b"EVA2NEU", 98, [(0x81, "810000"), (0x80, "800000"),
                              (0x81, "81bae8"), (0x81, "818c2e")]),
            (b"EVA2NEU", 98, [(0x81, "81abaa"), (0x80, "810000")]),
            (b"ANGIE-REGULAR", 98, [(0x7e, "810000")]),
            (b"STRASSACKER\\ANTIQUA PRISMA", 98, [(0x80, "810000"), (0x81, "810000")]),
            (b"STRASSACKER-2007\\ANTIQUA PARABEL", 98, [(0x80, "810000")]),
            (b"STRASSACKER\\ANTIQUA PARABEL_1", 98, [(0x80, "810000"), (0x81, "810000")]),
            (b"STRASSACKER\\SCHWERE BLOCK_1", 98, [(0x81, "810000")]),
            (b"EVA2NEU", 98, [(0x80, "81abaa"), (0x81, "818fe3")]),
            (b"KAPTALIS", 98, [(0x7c, "810000")]),
            (b"LUCIDA CALLIGRAPHY", 98, [(0x80, "810000")]),
            (b"CG TIMES (W1)", 98, [(0x81, "810000"), (0x81, "811142")]),
            (b"KAPTAL2", 98, [(0x80, "8096a8"), (0x81, "810000"),
                              (0x81, "80199c"), (0x7f, "805555"), (0x7f, "810000")]),
            (b"BRONZE\\STRASSACKER\\SCHWERE BLOCK", 106, [(0x80, "810000"), (0x81, "810000")]),
            (b"EVA4", 106, [(0x7d, "810000")]),
            (b"LAPIDAR1", 106, [(0x84, "810000")]),
        )
        for font, stride, markers in cases:
            with self.subTest(font=font):
                glyphs = b"AB\xfaCD"
                data = bytearray(344 + len(glyphs) * stride)
                data[0] = len(font)
                data[1:1 + len(font)] = font
                data[286] = len(glyphs)
                for i, char in enumerate(glyphs):
                    q = 344 + i * stride
                    marker, tail = markers[i % len(markers)]
                    data[q] = char
                    data[q + 1] = marker
                    data[q + 7:q + 10] = bytes.fromhex(tail)
                lines, warnings = extract_counter_lines(bytes(data))
                self.assertEqual(lines, [(font.decode(), glyphs)])
                self.assertEqual(warnings, [])

    def test_short_font_106(self):
        for font in (b"G4", b"DEMO-BANDZUG\\G4"):
            with self.subTest(font=font):
                data = bytearray(344 + 4 * 106)
                data[0] = len(font)
                data[1:1 + len(font)] = font
                data[286] = 4
                for i, char in enumerate(b"Test"):
                    q = 344 + i * 106
                    data[q] = char
                    data[q + 1] = 0x81
                    data[q + 7:q + 10] = b"\x81\x00\x00"
                self.assertEqual(extract_counter_lines(bytes(data)), ([(font.decode(), b"Test")], []))
                data[344 + 3 * 106 + 7] = 0
                lines, warnings = extract_counter_lines(bytes(data))
                self.assertEqual(lines, [])
                self.assertTrue(warnings)

    def test_distinct_font_paths(self):
        data = bytearray()
        for font in (b"Signum Standard\\Eva4", b"DEMO-ANTIQUA\\EVA4", b"ABLAGE\\EVA4P12"):
            line = bytearray(344 + 3 * 106)
            line[0] = len(font)
            line[1:1 + len(font)] = font
            line[286] = 3
            for i, char in enumerate(b"Das"):
                q = 344 + i * 106
                line[q] = char
                line[q + 1] = 0x81
                line[q + 7:q + 10] = b"\x81\x00\x00"
            data.extend(line)
        lines, warnings = extract_counter_lines(bytes(data))
        self.assertEqual(lines, [(r"Signum Standard\Eva4", b"Das"),
                                 (r"DEMO-ANTIQUA\EVA4", b"Das"),
                                 (r"ABLAGE\EVA4P12", b"Das")])
        self.assertEqual(warnings, [])

    def test_historical_grotesk_path(self):
        font = b"ABLAGE\\GROTESK"
        data = bytearray(99 + 3 * 80)
        data[0] = len(font)
        data[1:1 + len(font)] = font
        for i, char in enumerate(b"ABC"):
            q = 99 + i * 80
            data[q] = char
            data[q + 1] = 0x81
            data[q + 7:q + 10] = b"\x81\x00\x00"
        lines, warnings = extract_counter_lines(bytes(data))
        self.assertEqual(lines, [(font.decode(), b"ABC")])
        self.assertEqual(warnings, [])

    def test_ttf82_embedded_header_candidate(self):
        font = b"TTF\\AMERICANA BT BOLD"
        data = bytearray()
        for word in (b"FLAG", b"STONE"):
            line = bytearray(344 + len(word) * 98)
            line[0] = len(font)
            line[1:1 + len(font)] = font
            line[286] = len(word)
            if word == b"FLAG":
                fake = b"OnActivate"
                line[196] = len(fake)
                line[197:197 + len(fake)] = fake
            for i, char in enumerate(word):
                q = 344 + i * 98
                line[q:q + 10] = bytes([char]) + bytes.fromhex("820100000048810000")
            data.extend(line)
        self.assertEqual(extract_counter_lines(bytes(data)),
                         ([(font.decode(), b"FLAG"), (font.decode(), b"STONE")], []))

    def test_font_length_excludes_stale_suffix(self):
        for leaf in (b"Eva4", b"EVA2"):
            font = b"Signum Standard\\" + leaf
            for suffix in (b"QUA1", b"C", b""):
                with self.subTest(font=font, suffix=suffix):
                    data = bytearray(344 + 3 * 106)
                    data[0] = len(font)
                    data[1:1 + len(font + suffix)] = font + suffix
                    data[286] = 3
                    for i, char in enumerate(b"Das"):
                        q = 344 + i * 106
                        data[q] = char
                        data[q + 1] = 0x81
                        data[q + 7:q + 10] = b"\x81\x00\x00"
                    self.assertEqual(extract_counter_lines(bytes(data)),
                                     ([(font.decode(), b"Das")], []))
