"""Regression tests for incremental UTF-8 byte offsets."""
import statistics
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
        def measure(repetitions):
            data = b"Das Hausmeister ist gross. " * repetitions
            started = time.process_time()
            self.assertFalse(contains_whole_word(data, "Haus"))
            return time.process_time() - started

        # Warm caches before timing; alternate sizes to reduce order bias.
        measure(1_000)
        small, large = [], []
        for _ in range(3):
            small.append(measure(25_000))
            large.append(measure(100_000))
        small_median = statistics.median(small)
        large_median = statistics.median(large)
        self.assertGreater(small_median, 0)
        self.assertLess(large_median, 8 * small_median,
                        f"CPU time: {small_median:.3f}s -> {large_median:.3f}s")
