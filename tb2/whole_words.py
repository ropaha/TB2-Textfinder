"""Ganzwortsuche in Klartext und bekannten TB2-Glyphenprofilen."""
from __future__ import annotations
import re

from tb2.glyphs import WHOLE_WORD_ANCHORS, WHOLE_WORD_PROFILES, find_all, glyph_char_codes

def _record(data, pos, matches):
    return 0 <= pos < len(data) and matches(data, pos)

def _word_byte(value: int) -> bool:
    # Bei OEM- und ANSI-Codepages sind Buchstaben ab 0x80 unterschiedlich
    # belegt. Lieber einen fraglichen Nachbarn als Wortbestandteil behandeln.
    if value in (0x20, 0xfa, 0x2d): return False
    for encoding in ("cp850", "cp437", "cp1252", "latin-1"):
        char = bytes((value,)).decode(encoding, errors="replace")
        if char.isalnum() or char == "_":
            return True
    return False

def _word_neighbor(data, pos, stride):
    # Overlapping profiles can validate the same glyph with different
    # minimum lengths. Check every compatible stride at the boundary.
    return (0 <= pos < len(data) and _word_byte(data[pos])
            and any(_record(data, pos, validator)
                    for width, validator in WHOLE_WORD_PROFILES if width == stride))


def _blocked_single_glyph(data, pos):
    # A confirmed word neighbour takes precedence over an overlapping
    # profile that validates the same glyph but has no neighbours.
    return any(_record(data, pos, validator)
               and (_word_neighbor(data, pos - stride, stride)
                    or _word_neighbor(data, pos + stride, stride))
               for stride, validator in WHOLE_WORD_PROFILES)


def _word_char(char: str) -> bool:
    return char.isalnum() or char == "_"


def _glyph_match(data: bytes, term: str, case_sensitive: bool) -> bool:
    codes = [glyph_char_codes(ch, case_sensitive) for ch in term]
    if not codes or any(not c for c in codes):
        return False
    check_left = _word_char(term[0])
    check_right = _word_char(term[-1])
    single_word = len(term) == 1 and check_left
    size = len(data)
    for stride, kind, markers, offset in WHOLE_WORD_ANCHORS:
        distance = (len(term) - 1) * stride
        for first in codes[0]:
            for marker in markers:
                if offset == 1:
                    candidates = find_all(data, bytes((first,)) + marker)
                else:
                    candidates = (
                        pos - offset for pos in find_all(data, marker)
                        if pos >= offset and data[pos - offset] == first
                    )
                for start in candidates:
                    end = start + distance
                    if end >= size or not all(
                        data[start + i * stride] in allowed
                        and _record(data, start + i * stride, kind)
                        for i, allowed in enumerate(codes)
                    ):
                        continue
                    if single_word and _blocked_single_glyph(data, start):
                        continue
                    if ((not check_left or not _word_neighbor(data, start - stride, stride))
                            and (not check_right or not _word_neighbor(data, end + stride, stride))):
                        return True
    return False


def _utf8_continuation(data: bytes, pos: int) -> bool:
    """Check whether pos belongs to a strictly valid multibyte UTF-8 character."""
    if not 0x80 <= data[pos] <= 0xBF:
        return False
    start = pos
    while start > 0 and pos - start < 3 and 0x80 <= data[start] <= 0xBF:
        start -= 1
    lead = data[start]
    length = (2 if 0xC2 <= lead <= 0xDF else
              3 if 0xE0 <= lead <= 0xEF else
              4 if 0xF0 <= lead <= 0xF4 else 0)
    if not length or not start < pos < start + length:
        return False
    raw = data[start:start + length]
    if len(raw) != length:
        return False
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def _plain_match(data: bytes, term: str, case_sensitive: bool) -> bool:
    # Only word-character edges require an adjacent word boundary.
    left = r"(?<!\w)" if term and _word_char(term[0]) else ""
    right = r"(?!\w)" if term and _word_char(term[-1]) else ""
    pattern = re.compile(left + re.escape(term) + right,
                         0 if case_sensitive else re.IGNORECASE)
    # A different decoding must not turn a word character into a separator
    # at the same byte occurrence. Keep independent occurrences separate.
    term_pattern = re.compile(re.escape(term), pattern.flags)
    accepted = set()
    blocked = set()
    for encoding in ("utf-8", "cp850", "cp1252", "latin-1"):
        decoded = data.decode(encoding, errors="surrogateescape")
        # Matches are ordered and non-overlapping: encode each prefix gap once.
        byte_offset = 0
        last_end = 0
        for match in term_pattern.finditer(decoded):
            start, end = match.span()
            if encoding == "utf-8":
                byte_offset += len(decoded[last_end:start].encode(encoding, errors="surrogateescape"))
                length = len(decoded[start:end].encode(encoding, errors="surrogateescape"))
                span = (byte_offset, byte_offset + length)
                byte_offset += length
                last_end = end
            else:
                span = (start, end)
            if pattern.match(decoded, start):
                accepted.add(span)
            else:
                blocked.add(span)
    # A single-byte match can be the low byte of a UTF-16LE character.
    # Suppress that interpretation only when a contiguous UTF-16LE match
    # has a word-character neighbour in the same alignment.
    if b"\x00" in data:
        for offset in (0, 1):
            decoded = data[offset:].decode("utf-16le", errors="replace")
            if pattern.search(decoded):
                return True
            byte_offset = offset
            last_end = 0
            for match in term_pattern.finditer(decoded):
                # Encode each gap once, including supplementary characters.
                byte_offset += len(decoded[last_end:match.start()].encode("utf-16le"))
                start = byte_offset
                raw = match.group().encode("utf-16le")
                byte_offset += len(raw)
                last_end = match.end()
                if pattern.match(decoded, match.start()):
                    continue
                if data[start:start + len(raw)] != raw:
                    continue
                # Only suppress byte matches inside the same encoded occurrence.
                for pos in range(start, start + len(raw), 2):
                    if data[pos + 1] == 0:
                        blocked.add((pos, pos + 1))
    # A single-byte word character can also be a glyph surrounded by
    # binary control fields. Do not let that interpretation bypass a
    # confirmed glyph neighbour at the same byte position.
    if len(term) == 1 and _word_char(term):
        for start, end in accepted - blocked:
            if end != start + 1:
                continue
            if (not term.isascii() and _utf8_continuation(data, start)) or _blocked_single_glyph(data, start):
                blocked.add((start, end))
    return bool(accepted - blocked)

def contains_whole_word(data: bytes, term: str, case_sensitive: bool = False) -> bool:
    return bool(term) and (_plain_match(data, term, case_sensitive) or
                           _glyph_match(data, term, case_sensitive))
