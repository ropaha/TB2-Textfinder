"""Regression tests for the unified JPEG-skipping search path."""
import unittest
from unittest.mock import patch

from tb2.jpeg_fast import contains_term_fast, jpeg_ranges, search_data
from tb2.whole_words import contains_whole_word


def jpeg(payload):
    return b"\xff\xd8\xff\xe0" + (len(payload) + 2).to_bytes(2, "big") + payload + b"\xff\xd9"


def previous_search(data, term, case_sensitive, whole_word):
    candidate = contains_term_fast(data, term, case_sensitive)
    if not whole_word or not candidate:
        return candidate
    previous = 0
    for begin, end in jpeg_ranges(data):
        if begin > previous and contains_whole_word(data[previous:begin], term, case_sensitive):
            return True
        previous = max(previous, end)
    return previous < len(data) and contains_whole_word(data[previous:], term, case_sensitive)


class JpegSearchTests(unittest.TestCase):
    def test_jpeg_payload_is_skipped(self):
        for whole in (False, True):
            self.assertFalse(search_data(jpeg(b" Haus "), "Haus", whole_word=whole))
            self.assertTrue(search_data(jpeg(b"other") + b" Haus ", "Haus", whole_word=whole))
            self.assertFalse(search_data(b"Ha" + jpeg(b"other") + b"us", "Haus", whole_word=whole))

    def test_whole_word_candidate(self):
        self.assertTrue(search_data(b"Hausmeister", "Haus"))
        self.assertFalse(search_data(b"Hausmeister", "Haus", whole_word=True))

    def test_ranges_detected_once(self):
        data = b"Haus " + jpeg(b"Haus")
        with patch("tb2.jpeg_fast.jpeg_ranges", wraps=jpeg_ranges) as detect:
            self.assertTrue(search_data(data, "Haus", whole_word=True))
            self.assertEqual(detect.call_count, 1)

    def test_precomputed_ranges(self):
        for data in (b"Haus", jpeg(b"Haus"), b"", jpeg(b"other") + b"Haus"):
            spans = jpeg_ranges(data)
            expected = search_data(data, "Haus", whole_word=True)
            with patch("tb2.jpeg_fast.jpeg_ranges", side_effect=AssertionError("duplicate scan")):
                self.assertEqual(search_data(data, "Haus", whole_word=True, spans=spans), expected)

    def test_previous_search_parity(self):
        samples = (b"", b"Haus", b"HAUS", b"Hausmeister", b"HaUs",
                   "Müller Haus".encode("utf-16le"), b"\xff Haus",
                   jpeg(b"Haus"), b"Hausmeister" + jpeg(b"Haus") + b" Haus",
                   b"Ha" + jpeg(b"other") + b"us", b"\xff\xd8\xff\xe0 Haus",
                   jpeg(b"one") + b"Haus" + jpeg(b"two"))
        for data in samples:
            for term in ("Haus", "haus", "Müller", "", "other"):
                for case in (False, True):
                    for whole in (False, True):
                        with self.subTest(data=data, term=term, case=case, whole=whole):
                            self.assertEqual(search_data(data, term, case, whole),
                                             previous_search(data, term, case, whole))
