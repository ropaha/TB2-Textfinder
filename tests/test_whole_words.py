"""Regressionstests für die Ganzwortsuche."""
import unittest
from tb2.whole_words import contains_whole_word

def glyphs(text, stride=106):
    data = bytearray(stride * len(text) + 12)
    for i, ch in enumerate(text):
        pos = i * stride
        data[pos] = ord(ch)
        data[pos+1:pos+4] = b"\x81\x00\x00"
    return bytes(data)

class WholeWordTests(unittest.TestCase):
    def test_plain(self):
        for text, expected in [
            ("Hagen", True), ("Brigitte Wittenhagen", False),
            ("Hagenberg", False), ("Müller-Hagen", True),
            ("Hagen-Müller", True), ("(Hagen)", True),
            ("WITTENHAGEN", False), ("HAGEN", True)
        ]:
            with self.subTest(text=text):
                self.assertEqual(contains_whole_word(text.encode("utf-8"), "Hagen"), expected)

    def test_utf16_alignment(self):
        for prefix in (b"", b"\xff"):
            for text, expected in (
                ("Hagen", True), ("(Hagen)", True),
                ("Wittenhagen", False), ("Hagenberg", False),
                ("Müller-Hagen", True), ("Hagen_Müller", False),
            ):
                with self.subTest(prefix=prefix, text=text):
                    data = prefix + text.encode("utf-16le")
                    self.assertEqual(contains_whole_word(data, "Hagen"), expected)

    def test_special_word_boundaries(self):
        for neighbor, expected in (
            ("-", True), ("'", True), (" ", True), (".", True),
            (",", True), ("_", False), ("2", False), ("ä", False),
            ("Ö", False), ("ß", False),
        ):
            for text in (neighbor + "Hagen", "Hagen" + neighbor):
                for encoding in ("utf-8", "utf-16le", "cp1252", "cp850"):
                    with self.subTest(text=text, encoding=encoding):
                        self.assertEqual(
                            contains_whole_word(text.encode(encoding), "Hagen"), expected
                        )
                for encoding in ("cp1252", "cp850", "cp437"):
                    with self.subTest(text=text, glyph_encoding=encoding):
                        encoded = text.encode(encoding).decode("latin-1")
                        self.assertEqual(contains_whole_word(glyphs(encoded), "Hagen"), expected)

    def test_signum_space_boundaries(self):
        for text in ("X\xfaHagen", "Hagen\xfaX", "X\xfaHagen\xfaX"):
            with self.subTest(text=text):
                self.assertTrue(contains_whole_word(glyphs(text), "Hagen"))

    def test_glyph(self):
        for text, expected in [
            ("Hagen", True), ("Wittenhagen", False),
            ("Hagenberg", False), ("Müller-Hagen", True),
            ("Hagen-Müller", True), ("(Hagen)", True),
        ]:
            with self.subTest(text=text):
                self.assertEqual(contains_whole_word(glyphs(text), "Hagen"), expected)

    def test_utf16_single_character_boundaries(self):
        for text, term, expected in (
            ("a_b", "_", False), ("Haus", "a", False),
            ("123", "2", False), ("a b", "a", True),
            ("a _ b", "_", True), ("a_b _", "_", True),
            ("😀a_b", "_", False), ("a_b😀", "_", False),
        ):
            for prefix in (b"", b"\xff"):
                with self.subTest(text=text, term=term, prefix=prefix):
                    self.assertEqual(
                        contains_whole_word(prefix + text.encode("utf-16le"), term),
                        expected, (text, term, prefix)
                    )

    def test_utf16_many_blocked_occurrences(self):
        for prefix in (b"", b"\xff"):
            data = prefix + ("😀a_b " * 25000).encode("utf-16le")
            with self.subTest(prefix=prefix):
                self.assertFalse(contains_whole_word(data, "_"))
                self.assertTrue(contains_whole_word(data + " _ ".encode("utf-16le"), "_"))

    def test_single_character_glyph_boundaries(self):
        for stride in (80, 106):
            for text, term, expected in (
                ("a_b", "_", False), ("Haus", "a", False),
                ("123", "2", False), ("a _ b", "_", True),
                ("a_b _", "_", True),
            ):
                with self.subTest(stride=stride, text=text, term=term):
                    self.assertEqual(contains_whole_word(glyphs(text, stride), term), expected,
                                     f'stride={stride}, text={text!r}, term={term!r}')
            self.assertTrue(contains_whole_word(glyphs("a_b", stride) + b"\xff\xff _ ", "_"))

    def test_independent_single_byte_occurrence(self):
        self.assertTrue(contains_whole_word("a_b".encode("utf-16le") + b"\xff\xff _ ", "_"))


if __name__ == "__main__":
    unittest.main()
