"""Conservative UTF-8 continuation-byte boundary checks."""
import random
import re

from tb2.whole_words import (
    _blocked_single_glyph, _glyph_match, _word_char, _utf8_continuation,
    contains_whole_word,
)
from tb2.jpeg_fast import search_data

def previous_plain_match(data: bytes, term: str, case_sensitive: bool) -> bool:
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
            if _blocked_single_glyph(data, start):
                blocked.add((start, end))
    return bool(accepted - blocked)



def test_utf8_continuation_boundaries():
    for text in ("Ä", "€", "😀", "𐀀"):
        raw = text.encode("utf-8")
        assert not _utf8_continuation(raw, 0)
        assert all(_utf8_continuation(raw, i) for i in range(1, len(raw)))
    for raw in (b"\x84", b"\xc0\x84", b"\xe0\x80\x84",
                b"\xed\xa0\x84", b"\xf4\x90\x80\x84", b"\xe2\x84"):
        assert not _utf8_continuation(raw, len(raw) - 1)


def test_single_character_search():
    for search in (contains_whole_word, lambda d, t, c: search_data(d, t, c, True)):
        assert not search(b" \xc3\x84 ", "ä", True)
        assert search(b" \xc3\x84 ", "Ä", True)
        assert search(b" \xc3\x84 ", "ä", False)
        assert search(b" \xc3\x84\x81\x00\x00", "ä", True)


def test_legacy_plaintext_and_candidate_gate():
    for raw in (b" \x84 ", b" \xc3\x84 \xff \x84 ", b" \xc0\x84 "):
        assert contains_whole_word(raw, "ä", True)
        assert not search_data(raw, "ä", True, True)


def test_mixed_encoding_differential():
    rng = random.Random(23110)
    terms = ("ä", "Ä", "é", "ü", "ß", "a", "_", "Haus", "€", "猫")
    changed = 0
    for _ in range(5000):
        chunks = []
        for _ in range(rng.randrange(1, 6)):
            text = rng.choice(("Ä", "ä", "é", "ü", "ß", "€", "😀", "Haus", "a_b"))
            enc = rng.choice(("utf-8", "cp850", "cp1252", "utf-16le"))
            chunks.append(text.encode(enc, errors="replace"))
            chunks.append(rng.choice((b" ", b"\xff", b"", rng.randbytes(5))))
        data = b"".join(chunks)
        term = rng.choice(terms)
        for sensitive in (False, True):
            before = previous_plain_match(data, term, sensitive) or _glyph_match(data, term, sensitive)
            after = contains_whole_word(data, term, sensitive)
            if before != after:
                changed += 1
                assert before and not after
                assert len(term) == 1 and not term.isascii() and _word_char(term)
    assert changed
