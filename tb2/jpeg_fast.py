"""JPEG-Skip-Suche fuer TB2-Textfinder.

Originaldateien werden ausschliesslich gelesen. Die Suchroutine nutzt
dieselbe JPEG-Erkennung wie Benchmark V3.
"""
from collections.abc import Iterator, Sequence

from tb2.search_engine import contains_term
from tb2.whole_words import contains_whole_word

def jpeg_ranges(data: bytes) -> list[tuple[int, int]]:
    """Find structurally valid baseline/progressive JPEG streams.

    Parse marker segment lengths and entropy-coded scan data, including
    stuffed FF 00 and restart markers. Reject incomplete/invalid streams.
    """
    ranges = []
    cursor = 0
    while (start := data.find(b"\xff\xd8\xff", cursor)) != -1:
        pos = start + 2
        in_scan = False
        valid = True
        found_end = False
        while pos < len(data):
            if in_scan:
                next_ff = data.find(b"\xff", pos)
                if next_ff < 0:
                    valid = False
                    break
                pos = next_ff
                while pos < len(data) and data[pos] == 0xFF:
                    pos += 1
                if pos >= len(data):
                    valid = False
                    break
                marker = data[pos]
                if marker == 0x00 or 0xD0 <= marker <= 0xD7:
                    pos += 1
                    continue
                in_scan = False
            else:
                if data[pos] != 0xFF:
                    valid = False
                    break
                while pos < len(data) and data[pos] == 0xFF:
                    pos += 1
                if pos >= len(data):
                    valid = False
                    break
                marker = data[pos]
            pos += 1
            if marker == 0xD9:
                ranges.append((start, pos))
                found_end = True
                break
            if marker in (0xD8, 0x00) or 0xD0 <= marker <= 0xD7:
                valid = False
                break
            if pos + 2 > len(data):
                valid = False
                break
            length = int.from_bytes(data[pos:pos + 2], "big")
            if length < 2 or pos + length > len(data):
                valid = False
                break
            pos += length
            if marker == 0xDA:
                in_scan = True
        cursor = pos if valid and found_end else start + 3
    return ranges

def _plain_segments(data: bytes, spans: Sequence[tuple[int, int]]) -> Iterator[bytes]:
    """Yield unchanged regions outside sorted JPEG ranges."""
    if not spans:
        yield data
        return
    previous = 0
    for start, end in spans:
        if start > previous:
            yield data[previous:start]
        previous = max(previous, end)
    if previous < len(data):
        yield data[previous:]


def contains_term_fast(data: bytes, term: str, case_sensitive: bool = False,
                       *, spans: Sequence[tuple[int, int]] | None = None) -> bool:
    if spans is None:
        spans = jpeg_ranges(data)
    return any(contains_term(part, term, case_sensitive)
               for part in _plain_segments(data, spans))


def search_data(data: bytes, term: str, case_sensitive: bool = False,
                whole_word: bool = False,
                *, spans: Sequence[tuple[int, int]] | None = None) -> bool:
    """Search prepared data outside JPEGs; reuse ranges in both stages.

    Callers are responsible for resource-path masking before this search.
    Supplied ranges must correspond to the data and be sorted by offset.
    """
    if spans is None:
        spans = jpeg_ranges(data)
    # The substring filter does not cover every OEM plaintext character
    # or Unicode regex case equivalent. For non-ASCII single word
    # characters, let the whole-word matcher decide directly.
    if whole_word and len(term) == 1 and not term.isascii() and term.isalnum():
        return any(contains_whole_word(part, term, case_sensitive)
                   for part in _plain_segments(data, spans) if part)
    if not contains_term_fast(data, term, case_sensitive, spans=spans):
        return False
    if not whole_word:
        return True
    return any(contains_whole_word(part, term, case_sensitive)
               for part in _plain_segments(data, spans) if part)
