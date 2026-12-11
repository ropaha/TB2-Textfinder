"""Differential checks against the previous character-anchored glyph search."""
import random

from tb2.glyphs import WHOLE_WORD_PROFILES, glyph_char_codes
from tb2.whole_words import (
    _blocked_single_glyph, _glyph_match, _record, _word_char, _word_neighbor,
)

def previous_glyph_match(data: bytes, term: str, case_sensitive: bool) -> bool:
    codes = [glyph_char_codes(ch, case_sensitive) for ch in term]
    if not codes or any(not c for c in codes): return False
    check_left = _word_char(term[0])
    check_right = _word_char(term[-1])
    for stride, kind in WHOLE_WORD_PROFILES:
        for first in codes[0]:
            needle = bytes((first,))
            start = data.find(needle)
            while start >= 0:
                end = start + (len(term)-1)*stride
                if (end < len(data) and
                    all(data[start+i*stride] in allowed and
                        _record(data, start+i*stride, kind)
                        for i, allowed in enumerate(codes))):
                    left, right = start-stride, end+stride
                    if len(term) == 1 and _word_char(term) and _blocked_single_glyph(data, start):
                        start = data.find(needle, start+1)
                        continue
                    if ((not check_left or not _word_neighbor(data, left, stride))
                            and (not check_right or not _word_neighbor(data, right, stride))):
                        return True
                start = data.find(needle, start+1)
    return False


# Independent fixtures for all twelve profiles and variable marker alternatives.
FIXTURES = (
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
    (98, 1, b"\x81\x11\x22\x33\x44\x55\x81"),
    (106, 1, b"\x82\x11\x22\x33\x44\x55\x81\x00\x00"),
    (106, 1, b"\x81\x11\x22\x33\x44\x55\x81\x00\x00"),
) + tuple(
    (587, 1, bytes((marker, 1, 2, 3, 4, 5, 0x80)))
    for marker in (0x7e, 0x7f, 0x80, 0x81, 0x84)
)


def test_glyph_anchor_differential():
    rng = random.Random(23109)
    terms = ("Haus", "a", "Ä", "_", "2", "-", "a-b", "Müller", " ", "猫")
    for stride, offset, marker in FIXTURES:
        for i in range(500):
            term = rng.choice(terms)
            text = rng.choice(("", "X", "-", " ")) + term + rng.choice(("", "X", "-", " "))
            encoding = rng.choice(("cp850", "cp437", "cp1252", "latin-1"))
            raw = text.encode(encoding, errors="replace")
            prefix = rng.randrange(12)
            data = bytearray(rng.randbytes(prefix + (len(raw) - 1) * stride + 10))
            for j, char in enumerate(raw):
                pos = prefix + j * stride
                data[pos] = char
                data[pos + offset:pos + offset + len(marker)] = marker
            if i % 4 == 1:
                del data[rng.randrange(len(data)):]
            elif i % 4 == 2:
                data[rng.randrange(len(data))] = rng.randrange(256)
            elif i % 4 == 3:
                data = bytearray(rng.randbytes(len(data)))
            for sensitive in (False, True):
                assert _glyph_match(bytes(data), term, sensitive) == previous_glyph_match(
                    bytes(data), term, sensitive
                ), (stride, offset, marker, i, term, sensitive)
