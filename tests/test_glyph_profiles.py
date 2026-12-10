"""Characterization tests for existing glyph search profiles."""
import unittest

from tb2.search_engine import contains_term
from tb2.whole_words import contains_whole_word


# Independent fixtures: do not derive expected markers from production profiles.
PROFILES = (
    (106, 1, b"\x81\x00\x00"),
    (106, 1, b"\x81\x67\x66\x66\x66\x66\x81"),
    (80, 1, b"\x81\x00\x00"),
    (80, 7, b"\x81\x00\x00"),
    (98, 7, b"\x81\x00\x00"),
    (80, 1, b"\x81\x7c\xe9\xe4\x58\x09"),
    (80, 1, b"\x81\x11\x22\x33\x44\x55\x80"),
    (80, 1, b"\x80\x11\x22\x33\x44\x55\x81"),
    (80, 1, b"\x82\x11\x22\x33\x44\x55\x80"),
    (98, 1, b"\x80\x11\x22\x33\x44\x55\x80"),
    (106, 1, b"\x82\x11\x22\x33\x44\x55\x81\x00\x00"),
    (587, 1, b"\x84\x11\x22\x33\x44\x55\x80"),
)


def records(text, stride, offset, marker, tail=10):
    data = bytearray((len(text) - 1) * stride + tail)
    for i, char in enumerate(text):
        pos = i * stride
        data[pos] = ord(char)
        data[pos + offset:pos + offset + len(marker)] = marker
    return bytes(data)


class GlyphProfileTests(unittest.TestCase):
    def test_profiles(self):
        for stride, offset, marker in PROFILES:
            with self.subTest(stride=stride, offset=offset, marker=marker):
                data = records("AbCd", stride, offset, marker)
                self.assertTrue(contains_term(data, "abcd"))
                self.assertTrue(contains_whole_word(data, "abcd"))
                self.assertFalse(contains_term(data, "abcd", True))
                self.assertFalse(contains_whole_word(data, "abcd", True))
                self.assertFalse(contains_term(data, "abce"))
                self.assertFalse(contains_whole_word(data, "abce"))

    def test_word_boundaries(self):
        for stride, offset, marker in PROFILES:
            with self.subTest(stride=stride, offset=offset, marker=marker):
                for text in ("XAbCd", "AbCdX"):
                    data = records(text, stride, offset, marker)
                    self.assertTrue(contains_term(data, "abcd"))
                    self.assertFalse(contains_whole_word(data, "abcd"))
                data = records("-AbCd-", stride, offset, marker)
                self.assertTrue(contains_whole_word(data, "abcd"))

    def test_profile_specific_end_of_file_bounds(self):
        for stride, offset, marker in PROFILES:
            minimum = offset + len(marker)
            for tail in range(minimum, 11):
                with self.subTest(stride=stride, marker=marker, tail=tail):
                    data = records("AbCd", stride, offset, marker, tail)
                    self.assertTrue(contains_term(data, "abcd"))
                    self.assertTrue(contains_whole_word(data, "abcd"))
                    data = records("AbCdX", stride, offset, marker, tail)
                    self.assertTrue(contains_term(data, "abcd"))
                    self.assertFalse(contains_whole_word(data, "abcd"))

    def test_truncated_variable_record_is_not_a_match(self):
        marker = b"\x80\x11\x22\x33\x44\x55\x81"
        data = records("AbCd", 80, 1, marker)[:-3]
        self.assertFalse(contains_term(data, "abcd"))
        self.assertFalse(contains_whole_word(data, "abcd"))
