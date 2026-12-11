"""Experimental, read-only inspection of observed Signum font headers."""

import re

FONT_EXTENSIONS = frozenset(("FNT", "FN2", "FN3"))
PREFIX_SIZE = 0x359D + 255 * 257


def inspect_font(data: bytes, size: int) -> dict:
    header = ("@SIGNUM" if data.startswith(b"@SIGNUM FONT ") else
              "NoCoFNT" if data.startswith(b"\x07NoCoFNT") else None)
    name = None
    year = None
    if header is not None:
        match = re.match(rb'"([^"\x00-\x1f]{1,48})"', data[13:64])
        if match:
            name = match.group(1).decode("cp850")
        match = re.search(rb"\(c\) ([0-9]{4}), ZSS GmbH", data[:80])
        if match:
            year = int(match.group(1))
    result = dict(header=header, header_hex=data[:8].hex(), internal_name=name,
                  font_origin="customer_candidate" if header == "@SIGNUM" and name == "USER" else "unknown",
                  copyright_year=year, status="unknown", character_count=None,
                  characters=None, variant_count=None, variants=None,
                  glyph_count=None, variant_status="unknown", variant_entries=None)
    if header is None or len(data) < 0x359D:
        return result
    if (int.from_bytes(data[0x358C:0x3590], "little") != 0x3627 or
            int.from_bytes(data[0x3590:0x3594], "little") != size):
        return result
    count = data[0x79]
    raw = data[0x7A:0x7A + count]
    if not count or len(set(raw)) != count or any(c < 32 or c == 127 for c in raw):
        return result
    chars = raw.decode("cp850")
    result.update(status="experimental", character_count=count, characters=chars)
    marker = data[0x359C]
    if not marker:
        return result
    pos = 0x359D
    variants = {}
    entries = []
    for index in range(marker - 1):
        if pos + 4 > len(data) or data[pos] != 2:
            return result
        char = bytes((data[pos + 1],)).decode("cp850")
        number = data[pos + 2] - 48
        if char not in chars or not 1 <= number <= 9 or data[pos + 3] != index:
            return result
        if (char, number) in entries:
            return result
        entries.append((char, number))
        variants[char] = variants.get(char, 0) + 1
        pos += 4
    result.update(variant_status="experimental", variant_count=len(entries),
                  variants=variants, glyph_count=count + len(entries),
                  variant_entries=[{"character": c, "number": n} for c, n in entries])
    return result
