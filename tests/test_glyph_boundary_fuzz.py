"""Temporary differential diagnostic against the pre-fix dev matcher."""
import random
from tb2.whole_words import contains_whole_word as current

"""Ganzwortsuche in Klartext und bekannten TB2-Glyphenprofilen."""
import re

from tb2.muster import WHOLE_WORD_PROFILES
from tb2.search_engine import _glyph_char_codes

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


def _glyph_match(data: bytes, term: str, case_sensitive: bool) -> bool:
    codes = [_glyph_char_codes(ch, case_sensitive) for ch in term]
    if not codes or any(not c for c in codes): return False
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
                    if not _word_neighbor(data, left, stride) and not _word_neighbor(data, right, stride):
                        return True
                start = data.find(needle, start+1)
    return False

def _plain_match(data: bytes, term: str, case_sensitive: bool) -> bool:
    pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)",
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
    return bool(accepted - blocked)

def contains_whole_word(data: bytes, term: str, case_sensitive: bool = False) -> bool:
    return bool(term) and (_plain_match(data, term, case_sensitive) or
                           _glyph_match(data, term, case_sensitive))


def test_glyph_boundary_differential():
    rng = random.Random(23103)
    changes = 0
    for i in range(5000):
        term = rng.choice(("a", "_", "2", "Haus", "Hagen", "ab", "#"))
        text = rng.choice(("a_b", "Haus", "123", "a _ b", "Hagen", "ab", "a#b", " ")) + " " + rng.choice(("Haus", "Hagen", "a_b", "ab", " "))
        if i % 3 == 0:
            stride = rng.choice((80, 106))
            buf = bytearray(stride * len(text) + 12)
            for j, ch in enumerate(text):
                pos = j * stride
                buf[pos:pos+4] = bytes((ord(ch), 129, 0, 0))
            data = bytes(buf)
        elif i % 3 == 1:
            data = text.encode(rng.choice(("utf-8", "utf-16le", "cp850", "cp1252")))
        else:
            data = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 80))) + text.encode("ascii")
        for sensitive in (False, True):
            before = contains_whole_word(data, term, sensitive)
            after = current(data, term, sensitive)
            if before != after:
                changes += 1
                assert before and not after and len(term) == 1 and (term.isalnum() or term == "_"), (i, term, text, sensitive)
                assert i % 3 == 0, (i, term, text, sensitive)
    assert changes > 0
    print(f"Glyph differential: 10000 comparisons; {changes} suppressed hits")
