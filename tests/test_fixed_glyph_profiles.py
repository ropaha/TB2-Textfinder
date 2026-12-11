"""Verify fixed profile definitions against the previous search and validator order."""
import random

from tb2.glyphs import PROFILES, WHOLE_WORD_PROFILES, fixed_glyph_profiles


LEGACY = (
    ("SignumNext-Profil A", b"\x81\x00\x00", (106,)),
    ("SignumNext-Profil B", b"\x81\x67\x66\x66\x66\x66\x81", (106,)),
    ("Signum-Altformat", b"\x81\x00\x00", (80,)),
    ("Signum-Frühformat", b"\x81\x7c\xe9\xe4\x58\x09", (80,)),
    ("Signum-90er-Profil", b"\x81\x00\x00", (98,)),
)


def test_fixed_profile_order():
    assert PROFILES == LEGACY
    previous = tuple(
        (stride, marker, offset)
        for _, marker, strides in LEGACY
        for stride in strides
        for offset in ((1, 7) if stride == 80 and marker == b"\x81\x00\x00"
                       else ((7,) if stride == 98 else (1,)))
    )
    assert tuple(fixed_glyph_profiles()) == previous


def test_fixed_validator_differential():
    previous = (
        (106, b"\x81\x00\x00", 1),
        (106, b"\x81\x67\x66\x66\x66\x66\x81", 1),
        (80, b"\x81\x00\x00", 1),
        (80, b"\x81\x00\x00", 7),
        (98, b"\x81\x00\x00", 7),
        (80, b"\x81\x7c\xe9\xe4\x58\x09", 1),
    )
    rng = random.Random(23107)
    assert len(WHOLE_WORD_PROFILES) == 12
    for (stride, marker, offset), (actual_stride, validator) in zip(
        previous, WHOLE_WORD_PROFILES[:6]
    ):
        assert actual_stride == stride
        for i in range(1000):
            pos = rng.randrange(0, 20)
            data = bytearray(rng.randbytes(pos + offset + len(marker) + 10))
            if i % 3 != 0:
                data[pos + offset:pos + offset + len(marker)] = marker
            if i % 3 == 2:
                del data[rng.randrange(len(data)):]
            data = bytes(data)
            for candidate in (pos, pos - 1, pos + 1, -1, len(data)):
                expected = (
                    0 <= candidate
                    and candidate + offset + len(marker) <= len(data)
                    and data[candidate + offset:candidate + offset + len(marker)] == marker
                )
                assert validator(data, candidate) == expected
