"""Regression tests for the unified JPEG-skipping search path."""
import random
import unittest
from unittest.mock import patch

from tb2.jpeg_fast import jpeg_ranges, search_data
from tb2.whole_words import contains_whole_word
from tb2.search_engine import contains_term
from tb2.resource_paths import mask_resource_paths


def jpeg(payload):
    return b"\xff\xd8\xff\xe0" + (len(payload) + 2).to_bytes(2, "big") + payload + b"\xff\xd9"


def previous_search(data, term, case_sensitive, whole_word):
    spans = jpeg_ranges(data)
    if not spans:
        candidate = contains_term(data, term, case_sensitive)
    else:
        previous = 0
        candidate = False
        for start, end in spans:
            if start > previous and contains_term(data[previous:start], term, case_sensitive):
                candidate = True
                break
            previous = max(previous, end)
        else:
            candidate = previous < len(data) and contains_term(data[previous:], term, case_sensitive)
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

    def test_oem_single_word_outside_jpeg(self):
        raw = b" \x84 "
        self.assertFalse(search_data(jpeg(raw), "ä", True, True))
        self.assertTrue(search_data(jpeg(raw) + raw, "ä", True, True))
        self.assertFalse(search_data(raw, "ä", True, False))
        self.assertFalse(search_data(b" \xc3" + jpeg(b"other") + b"\x84x ", "ä", True, True))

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

    def test_seeded_fuzz_parity(self):
        rng = random.Random(23102)
        terms = ("Haus", "Müller", "A", "42", "a-b", "ß", "猫", "", "other")
        encodings = ("utf-8", "utf-16le", "cp850", "cp1252", "latin-1")
        hits = 0
        recovered = 0
        for index in range(5000):
            term = rng.choice(terms)
            word = rng.choice((term, term.upper(), term.lower(), term.swapcase(), "other"))
            encoded = word.encode(rng.choice(encodings), errors="replace")
            noise = rng.randbytes(rng.randrange(0, 40))
            text = rng.choice((b" ", b"x", b"_", b"", noise)) + encoded + rng.choice((b" ", b"x", b"", noise))
            category = index % 8
            if category == 0:
                data = text
            elif category == 1:
                data = noise + jpeg(text) + noise
            elif category == 2:
                data = text + jpeg(noise) + text
            elif category == 3:
                cut = rng.randrange(len(text) + 1)
                data = text[:cut] + jpeg(noise) + text[cut:]
            elif category == 4:
                data = jpeg(text)[:-2] + noise
            elif category == 5:
                stride = rng.choice((80, 98, 106, 587))
                glyphs = bytearray(stride * len(word))
                for i, char in enumerate(word.encode("cp850", errors="replace")):
                    pos = i * stride
                    glyphs[pos:pos + 10] = bytes([char]) + b"\x81\x00\x00\x00\x00\x00\x81\x00\x00"
                data = noise + bytes(glyphs) + jpeg(text)
            elif category == 6:
                data = jpeg(noise) + jpeg(text) + noise + text
            else:
                data = b"C:\\folder\\subfolder\\Haus.jpg " + noise + text
            data = mask_resource_paths(data)
            for case in (False, True):
                for whole in (False, True):
                    expected = previous_search(data, term, case, whole)
                    actual = search_data(data, term, case, whole)
                    if whole and len(term) == 1 and not term.isascii() and term.isalnum():
                        # Independently evaluate each non-JPEG region without
                        # the historically incomplete substring candidate gate.
                        boundaries = [0]
                        for start, end in jpeg_ranges(data):
                            boundaries.extend((start, end))
                        boundaries.append(len(data))
                        direct = any(
                            contains_whole_word(data[start:end], term, case)
                            for start, end in zip(boundaries[::2], boundaries[1::2])
                            if start < end
                        )
                        self.assertEqual(actual, direct, (index, term, case, whole))
                        if actual != expected:
                            self.assertTrue(actual and not expected)
                            recovered += 1
                    else:
                        self.assertEqual(actual, expected, (index, term, case, whole))
                    hits += actual
        self.assertGreater(recovered, 0)
        self.assertGreater(hits, 0)
        self.assertLess(hits, 20000)
