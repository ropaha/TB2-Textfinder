"""GUI-freie Suchfunktionen für Signum-TB2-Dateien.

Dieses Modul enthält die bytebasierte Text- und Glyphensuche sowie den
Dateizugriff für den Textfinder. Es importiert keine GUI-Komponenten.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re

from tb2.muster import (
    fixed_glyph_profiles,
    find_all,
    _glyph_80_marker_80,
    _glyph_80_marker_81,
    _glyph_587_variable,
    _glyph_80_marker_82,
    _glyph_98_variable,
    _glyph_106_variable,
)
from tb2.resource_paths import mask_resource_paths

_find_all = find_all


def _plain_needles(term: str, case_sensitive: bool) -> list[bytes]:
    variants = [term]
    if not case_sensitive:
        variants.extend([term.lower(), term.upper(), term.title()])
    needles: list[bytes] = []
    seen: set[bytes] = set()
    for variant in variants:
        for encoding in ("utf-8", "utf-16le"):
            try:
                raw = variant.encode(encoding)
            except UnicodeEncodeError:
                continue
            if raw and raw not in seen:
                seen.add(raw)
                needles.append(raw)
        try:
            raw = variant.encode("latin-1")
        except UnicodeEncodeError:
            continue
        if raw and raw not in seen:
            seen.add(raw)
            needles.append(raw)
    return needles


@lru_cache(maxsize=128)
def _plain_case_patterns(term: str) -> tuple[re.Pattern, ...]:
    # Keep encodings separate: alternatives are per character, not per byte.
    patterns = []
    for encoding in ("utf-8", "utf-16le", "latin-1"):
        parts = []
        for char in term:
            variants = {char, char.lower(), char.upper(), char.title()}
            encoded = set()
            for variant in variants:
                if len(variant) != 1:
                    continue
                try:
                    encoded.add(variant.encode(encoding))
                except UnicodeEncodeError:
                    continue
            if not encoded:
                break
            parts.append(b"(?:" + b"|".join(re.escape(raw) for raw in sorted(encoded)) + b")")
        else:
            if parts:
                patterns.append(re.compile(b"".join(parts)))
    return tuple(patterns)


def _glyph_char_codes(char: str, case_sensitive: bool) -> set[int]:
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


def _matches_glyph_profile(data: bytes, term: str, marker: bytes,
                           stride: int, case_sensitive: bool, marker_offset: int = 1) -> bool:
    """Check one character per record with the selected record spacing."""
    if not term:
        return False

    char_codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not codes for codes in char_codes):
        return False

    # Locate possible first records, then verify each character's encoded byte.
    for first_code in char_codes[0]:
        if marker_offset == 1:
            candidates = _find_all(data, bytes([first_code]) + marker)
        else:
            candidates = (pos - marker_offset for pos in _find_all(data, marker)
                          if pos >= marker_offset and data[pos - marker_offset] == first_code)
        for start in candidates:
            matched = True
            for index, allowed_codes in enumerate(char_codes):
                pos = start + index * stride
                if pos + marker_offset + len(marker) > len(data):
                    matched = False
                    break
                if data[pos] not in allowed_codes:
                    matched = False
                    break
                if data[pos + marker_offset:pos + marker_offset + len(marker)] != marker:
                    matched = False
                    break
            if matched:
                return True
    return False



def _matches_variable_profile(data, codes, stride, markers, minimum_bytes, validate):
    """Match encoded characters at a fixed stride using a record validator."""
    if not codes or any(not allowed for allowed in codes):
        return False
    # Anchor on control bytes instead of scanning every byte position.
    for marker in markers:
        for marker_pos in _find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or data[start] not in codes[0]:
                continue
            if start + (len(codes) - 1) * stride + minimum_bytes > len(data):
                continue
            if all(data[start + i * stride] in allowed
                   and validate(data, start + i * stride)
                   for i, allowed in enumerate(codes)):
                return True
    return False


_VARIABLE_SEARCH_PROFILES = (
    (80, (b"\x81",), 8, _glyph_80_marker_81),
    (587, (b"\x7e", b"\x7f", b"\x80", b"\x81", b"\x84"), 8, _glyph_587_variable),
    (80, (b"\x80",), 8, _glyph_80_marker_80),
    (80, (b"\x82",), 8, _glyph_80_marker_82),
    (98, (b"\x80", b"\x81"), 8, _glyph_98_variable),
    (106, (b"\x81", b"\x82"), 10, _glyph_106_variable),
)


def _matches_legacy_mixed_records(data: bytes, term: str, case_sensitive: bool) -> bool:
    """1990s Signum glyphs retained in SignumNext files.

    Observed in a 1993 document (80-byte records) and its edited 2026 copy
    (106-byte records). The first glyph has 82 + variable five bytes +
    81 00 00; following glyphs have 82 + variable five bytes +
    80 XX YY, with the same XX YY pair throughout a word.
    Requiring the control-byte structure and consistent pair avoids
    matching arbitrary bytes merely because they are 80/106 apart.
    """
    if len(term) < 2:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not allowed for allowed in codes):
        return False

    for stride in (80, 106):
        for first in codes[0]:
            for start in _find_all(data, bytes((first, 0x82))):
                end = start + (len(term) - 1) * stride + 10
                if end > len(data) or data[start + 7:start + 10] != b"\x81\x00\x00":
                    continue
                pair = data[start + stride + 8:start + stride + 10]
                if not pair or len(pair) != 2:
                    continue
                if all(
                    data[pos] in allowed
                    and data[pos + 1] == 0x82
                    and data[pos + 7] == 0x80
                    and data[pos + 8:pos + 10] == pair
                    for pos, allowed in (
                        (start + i * stride, allowed)
                        for i, allowed in enumerate(codes[1:], start=1)
                    )
                ):
                    return True
    return False


def contains_term(data: bytes, term: str, case_sensitive: bool = False) -> bool:
    if any(data.find(needle) >= 0 for needle in _plain_needles(term, case_sensitive)):
        return True
    if not case_sensitive and any(pattern.search(data) for pattern in _plain_case_patterns(term)):
        return True
    for stride, marker, marker_offset in fixed_glyph_profiles():
        if _matches_glyph_profile(data, term, marker, stride, case_sensitive, marker_offset):
            return True
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    for stride, markers, minimum_bytes, validate in _VARIABLE_SEARCH_PROFILES:
        if _matches_variable_profile(data, codes, stride, markers, minimum_bytes, validate):
            return True
    return _matches_legacy_mixed_records(data, term, case_sensitive)



def scan_file(path: Path, term: str, case_sensitive: bool, whole_word: bool = False) -> tuple[bool, str | None]:
    try:
        data = path.read_bytes()
    except OSError as exc:
        return False, str(exc)
    data = mask_resource_paths(data)
    candidate = contains_term(data, term, case_sensitive)
    if whole_word and candidate:
        from tb2.whole_words import contains_whole_word
        return contains_whole_word(data, term, case_sensitive), None
    return (candidate if not whole_word else False), None

