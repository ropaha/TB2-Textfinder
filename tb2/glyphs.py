"""Shared empirical TB2 glyph profiles and character encodings."""

# Name, marker, stride, (marker offset, historical whole-word order).
_FIXED_PROFILE_DEFINITIONS = (
    # Newer and intermediate generations: 106-byte records.
    ("SignumNext-Profil A", b"\x81\x00\x00", 106, ((1, 0),)),
    ("SignumNext-Profil B", b"\x81\x67\x66\x66\x66\x66\x81", 106, ((1, 1),)),
    # Mid-1990s: 80-byte records with two observed marker offsets.
    ("Signum-Altformat", b"\x81\x00\x00", 80, ((1, 2), (7, 3))),
    # Late 1980s: distinct marker immediately after the character.
    ("Signum-Frühformat", b"\x81\x7C\xE9\xE4\x58\x09", 80, ((1, 5),)),
    # 1990–1993: 98-byte records with a six-byte prefix before the marker.
    ("Signum-90er-Profil", b"\x81\x00\x00", 98, ((7, 4),)),
)

# Preserve the legacy profile view used by the negative tester.
PROFILES = tuple(
    (name, marker, (stride,))
    for name, marker, stride, _ in _FIXED_PROFILE_DEFINITIONS
)


def find_all(data: bytes, needle: bytes):
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            return
        yield pos
        start = pos + 1


def _has_glyph_pattern(data, minimum, stride, tail, markers, validator):
    """Check consecutive plausible glyphs using the profile's own validator."""
    minimum = max(3, minimum)
    required = (minimum - 1) * stride + tail
    for marker in markers:
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + required > len(data):
                continue
            if all(validator(data, start + i * stride)
                   and (32 <= data[start + i * stride] <= 126
                        or data[start + i * stride] >= 0x80)
                   for i in range(minimum)):
                return True
    return False


def glyph_80_marker_81(data: bytes, pos: int) -> bool:
    """80-byte glyphs with marker 0x81 and control byte 0x80/0x81 at +7."""
    return (pos >= 0 and pos + 8 <= len(data)
            and data[pos + 1] == 0x81
            and data[pos + 7] in (0x80, 0x81))


def glyph_80_marker_80(data: bytes, pos: int) -> bool:
    """Early 80-byte glyphs with marker 0x80 and variable control bytes."""
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] == 0x80
            and data[pos + 7] in (0x80, 0x81))


def has_glyph_80_marker_80_pattern(data: bytes, minimum: int = 3) -> bool:
    return _has_glyph_pattern(data, minimum, 80, 8, (b"\x80",), glyph_80_marker_80)


def has_glyph_80_marker_81_pattern(data: bytes, minimum: int = 3) -> bool:
    """Detect at least three plausible records with marker 0x81."""
    return _has_glyph_pattern(data, minimum, 80, 8, (b"\x81",), glyph_80_marker_81)


def glyph_587_variable(data: bytes, pos: int) -> bool:
    """587-byte glyphs with observed control bytes 7E/7F/80/81/84."""
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] in (0x7E, 0x7F, 0x80, 0x81, 0x84)
            and data[pos + 7] in (0x80, 0x81))


def has_glyph_587_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    """Detect at least three consecutive plausible 587-byte glyphs."""
    return _has_glyph_pattern(data, minimum, 587, 8, (b"\x7e", b"\x7f", b"\x80", b"\x81", b"\x84"), glyph_587_variable)


def glyph_80_marker_82(data: bytes, pos: int) -> bool:
    """80-byte glyphs with marker 0x82 and control byte 0x80/0x81 at +7."""
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] == 0x82
            and data[pos + 7] in (0x80, 0x81))


def has_glyph_80_marker_82_pattern(data: bytes, minimum: int = 3) -> bool:
    return _has_glyph_pattern(data, minimum, 80, 8, (b"\x82",), glyph_80_marker_82)


def glyph_98_variable(data: bytes, pos: int) -> bool:
    """98-byte glyphs with control bytes 0x80/0x81 at +1 and +7 (observed in 2006)."""
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] in (0x80, 0x81)
            and data[pos + 7] in (0x80, 0x81))


def has_glyph_98_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    return _has_glyph_pattern(data, minimum, 98, 8, (b"\x80", b"\x81"), glyph_98_variable)


def glyph_106_variable(data: bytes, pos: int) -> bool:
    """106-byte glyphs observed in 2018/2020, with marker 0x81/0x82 at +1
    and required trailer 81 00 00 at +7..+9.
    """
    return (0 <= pos and pos + 10 <= len(data)
            and data[pos + 1] in (0x81, 0x82)
            and data[pos + 7:pos + 10] == b"\x81\x00\x00")


def has_glyph_106_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    return _has_glyph_pattern(data, minimum, 106, 10, (b"\x81", b"\x82"), glyph_106_variable)


def fixed_glyph_profiles():
    """Expand fixed profiles into (stride, marker, marker offset) variants."""
    for _, marker, stride, variants in _FIXED_PROFILE_DEFINITIONS:
        for offset, _ in variants:
            yield stride, marker, offset


def _fixed_record(marker, offset):
    def matches(data, pos):
        return (0 <= pos and pos + offset + len(marker) <= len(data)
                and data[pos + offset:pos + offset + len(marker)] == marker)
    return matches


def _whole_word_fixed_profiles():
    ordered = sorted(
        (order, stride, marker, offset)
        for _, marker, stride, variants in _FIXED_PROFILE_DEFINITIONS
        for offset, order in variants
    )
    return tuple((stride, marker, offset) for _, stride, marker, offset in ordered)


# Each search anchor is a necessary part of its validator's record.
# Preserve the historical whole-word order and validator identities.
WHOLE_WORD_ANCHORS = tuple(
    (stride, _fixed_record(marker, offset), (marker,), offset)
    for stride, marker, offset in _whole_word_fixed_profiles()
) + (
    (80, glyph_80_marker_81, (b"\x81",), 1),
    (80, glyph_80_marker_80, (b"\x80",), 1),
    (80, glyph_80_marker_82, (b"\x82",), 1),
    (98, glyph_98_variable, (b"\x80", b"\x81"), 1),
    (106, glyph_106_variable, (b"\x81", b"\x82"), 1),
    (587, glyph_587_variable, (b"\x7e", b"\x7f", b"\x80", b"\x81", b"\x84"), 1),
)
WHOLE_WORD_PROFILES = tuple(
    (stride, validator) for stride, validator, _, _ in WHOLE_WORD_ANCHORS
)


def glyph_char_codes(char: str, case_sensitive: bool) -> set[int]:
    """Return possible one-byte character codes used by older TB2 text records.

    SignumNext examples show OEM code-page values (for example ä = 0x84),
    so ASCII-only matching is insufficient. We test common German/Windows
    single-byte encodings while retaining the original character positions.
    """
    variants = {char}
    if not case_sensitive:
        lower = char.lower()
        upper = char.upper()
        if len(lower) == 1:
            variants.add(lower)
        if len(upper) == 1:
            variants.add(upper)

    codes: set[int] = set()
    for variant in variants:
        for encoding in ("cp850", "cp437", "cp1252", "latin-1"):
            try:
                raw = variant.encode(encoding)
            except UnicodeEncodeError:
                continue
            if len(raw) == 1:
                codes.add(raw[0])
    if char == " ":
        codes.add(0xFA)  # Leerzeichen in älteren Signum-Glyphenfolgen
    return codes
