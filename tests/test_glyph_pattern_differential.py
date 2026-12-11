"""Seeded differential tests against the pre-refactoring pattern loops."""
import random

from tb2.glyphs import (
    find_all,
    glyph_80_marker_80, has_glyph_80_marker_80_pattern,
    glyph_80_marker_81, has_glyph_80_marker_81_pattern,
    glyph_587_variable, has_glyph_587_variable_pattern,
    glyph_80_marker_82, has_glyph_80_marker_82_pattern,
    glyph_98_variable, has_glyph_98_variable_pattern,
    glyph_106_variable, has_glyph_106_variable_pattern,
)


def old_80_marker_80_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker_pos in find_all(data, b"\x80"):
        start = marker_pos - 1
        if start < 0 or start + (minimum - 1) * 80 + 8 > len(data):
            continue
        if all(glyph_80_marker_80(data, start + i * 80)
               and (32 <= data[start + i * 80] <= 126
                    or data[start + i * 80] >= 0x80)
               for i in range(minimum)):
            return True
    return False


def old_80_marker_81_pattern(data: bytes, minimum: int = 3) -> bool:
    """Mindestens drei plausible Datensätze mit variablem Marker."""
    if minimum < 3:
        minimum = 3
    for marker_pos in find_all(data, b"\x81"):
        start = marker_pos - 1
        if start < 0:
            continue
        if all(glyph_80_marker_81(data, start + i * 80)
               and (32 <= data[start + i * 80] <= 126
                    or data[start + i * 80] >= 0x80)
               for i in range(minimum)
               if start + i * 80 < len(data)):
            if start + (minimum - 1) * 80 + 8 <= len(data):
                return True
    return False


def old_587_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    """Mindestens drei aufeinanderfolgende plausible 587-Byte-Zeichen."""
    minimum = max(3, minimum)
    for marker in (b"\x7e", b"\x7f", b"\x80", b"\x81", b"\x84"):
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + (minimum - 1) * 587 + 8 > len(data):
                continue
            if all(glyph_587_variable(data, start + i * 587)
                   and (32 <= data[start + i * 587] <= 126
                        or data[start + i * 587] >= 0x80)
                   for i in range(minimum)):
                return True
    return False


def old_80_marker_82_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker_pos in find_all(data, b"\x82"):
        start = marker_pos - 1
        if start < 0 or start + (minimum - 1) * 80 + 8 > len(data):
            continue
        if all(glyph_80_marker_82(data, start + i * 80)
               and (32 <= data[start + i * 80] <= 126
                    or data[start + i * 80] >= 0x80)
               for i in range(minimum)):
            return True
    return False


def old_98_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker in (b"\x80", b"\x81"):
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + (minimum - 1) * 98 + 8 > len(data):
                continue
            if all(glyph_98_variable(data, start + i * 98)
                   and (32 <= data[start + i * 98] <= 126
                        or data[start + i * 98] >= 0x80)
                   for i in range(minimum)):
                return True
    return False


def old_106_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker in (b"\x81", b"\x82"):
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + (minimum - 1) * 106 + 10 > len(data):
                continue
            if all(glyph_106_variable(data, start + i * 106)
                   and (32 <= data[start + i * 106] <= 126
                        or data[start + i * 106] >= 0x80)
                   for i in range(minimum)):
                return True
    return False


PROFILES = (
    (80, 8, bytes.fromhex("80"), old_80_marker_80_pattern, has_glyph_80_marker_80_pattern),
    (80, 8, bytes.fromhex("81"), old_80_marker_81_pattern, has_glyph_80_marker_81_pattern),
    (587, 8, bytes.fromhex("7e 7f 80 81 84"), old_587_variable_pattern, has_glyph_587_variable_pattern),
    (80, 8, bytes.fromhex("82"), old_80_marker_82_pattern, has_glyph_80_marker_82_pattern),
    (98, 8, bytes.fromhex("80 81"), old_98_variable_pattern, has_glyph_98_variable_pattern),
    (106, 10, bytes.fromhex("81 82"), old_106_variable_pattern, has_glyph_106_variable_pattern),
)


def test_pattern_detection_parity():
    rng = random.Random(23106)
    for stride, tail, markers, old, new in PROFILES:
        for i in range(1000):
            count = rng.randrange(1, 7)
            prefix = rng.randbytes(rng.randrange(12))
            data = bytearray(prefix + rng.randbytes((count - 1) * stride + tail))
            for j in range(count):
                pos = len(prefix) + j * stride
                data[pos] = rng.choice((31, 32, 65, 126, 127, 128, 250, 255))
                data[pos + 1] = rng.choice(markers)
                data[pos + 7] = rng.choice((0x80, 0x81))
                if tail == 10:
                    data[pos + 7:pos + 10] = b"\x81\x00\x00"
            if i % 3 == 0:
                data = data[:rng.randrange(len(data) + 1)]
            elif i % 3 == 1:
                data[rng.randrange(len(data))] = rng.randrange(256)
            for minimum in (-1, 2, 3, 4, 6):
                assert old(bytes(data), minimum) == new(bytes(data), minimum), (stride, i, minimum)
