"""GUI-freie Suchfunktionen für Signum-TB2-Dateien.

Dieses Modul enthält die bytebasierte Text- und Glyphensuche sowie den
Dateizugriff für den Textfinder. Es importiert keine GUI-Komponenten.
"""
from __future__ import annotations

from pathlib import Path

from tb2.muster import (
    PROFILES,
    find_all,
    _early_80_record,
    _variable_marker_record,
    _wide_587_record,
    _early_82_record,
    _variable_98_record,
    _variable_106_record,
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



def _matches_early_80(data: bytes, term: str, case_sensitive: bool) -> bool:
    if not term:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not c for c in codes):
        return False
    for marker_pos in _find_all(data, b"\x80"):
        start = marker_pos - 1
        if start < 0 or data[start] not in codes[0]:
            continue
        if start + (len(codes) - 1) * 80 + 8 > len(data):
            continue
        if all(data[start + i * 80] in allowed
               and _early_80_record(data, start + i * 80)
               for i, allowed in enumerate(codes)):
            return True
    return False


def _matches_variable_80(data: bytes, term: str, case_sensitive: bool) -> bool:
    if not term:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not c for c in codes):
        return False
    # Marker als Anker, statt alle Bytepositionen zu durchsuchen.
    for marker_pos in _find_all(data, b"\x81"):
        start = marker_pos - 1
        if start < 0 or data[start] not in codes[0]:
            continue
        if all(pos + 8 <= len(data)
               and data[pos] in allowed
               and _variable_marker_record(data, pos)
               for pos, allowed in ((start + i * 80, c) for i, c in enumerate(codes))):
            return True
    return False


def _matches_wide_587(data: bytes, term: str, case_sensitive: bool) -> bool:
    if not term:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not c for c in codes):
        return False
    for marker in (b"\x7e", b"\x7f", b"\x80", b"\x81", b"\x84"):
        for marker_pos in _find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or data[start] not in codes[0]:
                continue
            last = start + (len(codes) - 1) * 587
            if last + 8 > len(data):
                continue
            if all(data[start + i * 587] in allowed
                   and _wide_587_record(data, start + i * 587)
                   for i, allowed in enumerate(codes)):
                return True
    return False


def _matches_early_82(data: bytes, term: str, case_sensitive: bool) -> bool:
    if not term:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not c for c in codes):
        return False
    for marker_pos in _find_all(data, b"\x82"):
        start = marker_pos - 1
        if start < 0 or data[start] not in codes[0]:
            continue
        if start + (len(codes) - 1) * 80 + 8 > len(data):
            continue
        if all(data[start + i * 80] in allowed
               and _early_82_record(data, start + i * 80)
               for i, allowed in enumerate(codes)):
            return True
    return False


def _matches_variable_98(data: bytes, term: str, case_sensitive: bool) -> bool:
    if not term:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not c for c in codes):
        return False
    for marker in (b"\x80", b"\x81"):
        for marker_pos in _find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or data[start] not in codes[0]:
                continue
            if start + (len(codes) - 1) * 98 + 8 > len(data):
                continue
            if all(data[start + i * 98] in allowed
                   and _variable_98_record(data, start + i * 98)
                   for i, allowed in enumerate(codes)):
                return True
    return False


def _matches_variable_106(data: bytes, term: str, case_sensitive: bool) -> bool:
    if not term:
        return False
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if any(not c for c in codes):
        return False
    for marker in (b"\x81", b"\x82"):
        for marker_pos in _find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or data[start] not in codes[0]:
                continue
            if start + (len(codes) - 1) * 106 + 10 > len(data):
                continue
            if all(data[start + i * 106] in allowed
                   and _variable_106_record(data, start + i * 106)
                   for i, allowed in enumerate(codes)):
                return True
    return False


def _matches_legacy_mixed_records(data: bytes, term: str, case_sensitive: bool) -> bool:
    """1990s Signum glyphs retained in SignumNext files.

    Observed in 9300061.TB2 (80-byte records) and its edited 2026 copy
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
    for _profile_name, marker, strides in PROFILES:
        for stride in strides:
            # Auch bei 80-Byte-Datensaetzen kommt ein variabler 6-Byte-Vorspann
            # vor (z. B. 9000143.TB2). Die Marker beginnen dann bei +7.
            offsets = (1, 7) if stride == 0x50 and marker == b"\x81\x00\x00" else ((7,) if stride == 0x62 else (1,))
            for marker_offset in offsets:
                if _matches_glyph_profile(data, term, marker, stride, case_sensitive, marker_offset):
                    return True
    return (_matches_variable_80(data, term, case_sensitive)
            or _matches_wide_587(data, term, case_sensitive)
            or _matches_early_80(data, term, case_sensitive)
            or _matches_early_82(data, term, case_sensitive)
            or _matches_variable_98(data, term, case_sensitive)
            or _matches_variable_106(data, term, case_sensitive)
            or _matches_legacy_mixed_records(data, term, case_sensitive))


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

