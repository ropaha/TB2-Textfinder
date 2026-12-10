import unittest
from tb2.muster import extract_counter_lines, _glyph_variable_contour_72

class VariableEvaTests(unittest.TestCase):
    def fixture(self):
        start = 10
        data = bytearray(start + 355)
        data[:4] = bytes.fromhex("5308cdab")
        data[start-1:start+7] = b"\x07EVA2NEU"
        data[start+285] = 3
        for i, char in enumerate(b"ABC"):
            if i:
                data.extend(bytes(69))
            size = 5 * (i + 2)
            data.extend(size.to_bytes(4, "little"))
            data.extend(bytes(size + 4))
            g = bytearray(72)
            g[:10] = bytes([char, 0x80]) + bytes(5) + b"\x81\x00\x00"
            g[51] = char
            g[52:72] = b"\x01\x02\x03\x04" * 5
            data.extend(g)
        return data, start

    def test_variable(self):
        data, start = self.fixture()
        self.assertEqual(extract_counter_lines(bytes(data)), ([("EVA2NEU", b"ABC")], []))

    def test_truncated(self):
        data, start = self.fixture()
        self.assertIsNone(_glyph_variable_contour_72(data[:-1], start, len(data)-1))

    def test_bad_length(self):
        data, start = self.fixture()
        data[start+355] = 11
        self.assertIsNone(_glyph_variable_contour_72(data, start, len(data)))

    def test_jpeg_skip_preserves_version(self):
        from unittest.mock import patch
        from tb2.counter import counter_lines
        data, _ = self.fixture()
        prefix = bytes.fromhex("5308cdab") + bytes(100)
        document = prefix + bytes(data[4:])
        with patch("tb2.jpeg_fast.jpeg_ranges", return_value=[(4, len(prefix))]):
            self.assertEqual(counter_lines(document, "fast"), ([("EVA2NEU", b"ABC")], []))
