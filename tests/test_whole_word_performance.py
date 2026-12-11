"""Regression tests for incremental UTF-8 byte offsets."""
import time
import unittest

from tb2.whole_words import contains_whole_word


class WholeWordScalingTests(unittest.TestCase):
    def test_utf8_offsets_after_multibyte_characters(self):
        for text, expected in (
            ("ÄÖÜ Hausmeister ÄÖÜ Haus", True),
            ("ÄÖÜ Hausmeister ÄÖÜ", False),
            ("ÄÖÜ Haus ÄÖÜ Hausmeister", True),
        ):
            with self.subTest(text=text):
                self.assertEqual(contains_whole_word(text.encode("utf-8"), "Haus"), expected)

    def test_invalid_utf8_prefix(self):
        self.assertTrue(contains_whole_word(b"\xff " + "ÄÖÜ Haus".encode("utf-8"), "Haus"))
        self.assertFalse(contains_whole_word(b"\xff " + "ÄÖÜ Hausmeister".encode("utf-8"), "Haus"))

    def test_many_matches_do_not_scale_quadratically(self):
        data = b"Das Hausmeister ist gross. " * 100_000
        started = time.perf_counter()
        self.assertFalse(contains_whole_word(data, "Haus"))
        self.assertLess(time.perf_counter() - started, 10.0)
