"""Experimental, read-only inspection of observed Signum font headers."""

import re

FONT_EXTENSIONS = frozenset(("FNT", "FN2", "FN3"))
PREFIX_SIZE = 0x359D + 255 * 257


def decode_characters(raw: bytes) -> str:
    """Decode CP850 with the observed DOS section-sign mapping."""
    return raw.decode("cp850").replace("\x15", "§")


def inspect_font(data: bytes, size: int) -> dict:
    header = (data[:7].decode("ascii") if len(data) >= 13 and
              32 <= data[0] <= 126 and data[1:13] == b"SIGNUM FONT " else
              "NoCoFNT" if data.startswith(b"\x07NoCoFNT") else None)
    name = None
    year = None
    if header is not None:
        match = re.match(rb'"([^"\x00-\x1f]{1,48})"', data[13:64])
        if not match and header != "NoCoFNT":
            match = re.match(rb"\( *([^()]{1,48}?) *\)", data[13:80])
        if match:
            name = match.group(1).decode("cp850").strip()
        match = re.search(rb"\(c\) ([0-9]{4}), ZSS GmbH", data[:80])
        if match:
            year = int(match.group(1))
    result = dict(header=header, header_hex=data[:8].hex(), internal_name=name,
                  font_origin="customer_candidate" if header == "@SIGNUM" and name == "USER" else "unknown",
                  copyright_year=year, status="unknown", character_count=None,
                  characters=None, character_codes=None, variant_count=None, variants=None,
                  glyph_count=None, variant_status="unknown", variant_entries=None,
                  variant_scope="stored_entries", reason=None)
    if data.startswith(b"\x1fFONT-TABELLE NICHT GELADEN"):
        result.update(status="invalid", reason="font_table_not_loaded")
        return result
    if header is None or len(data) < 0x359D:
        result["reason"] = "unknown_header" if header is None else "truncated_header"
        return result
    if (int.from_bytes(data[0x358C:0x3590], "little") not in (0x3625, 0x3627) or
            size not in (int.from_bytes(data[0x3590:0x3594], "little"),
                         int.from_bytes(data[0x3598:0x359C], "little"))):
        result["reason"] = "unexpected_structure_or_size"
        return result
    count = data[0x79]
    raw = data[0x7A:0x7A + count]
    if not count or len(set(raw)) != count or any((c < 32 and c != 0x15) or c == 127 for c in raw):
        result["reason"] = "invalid_character_table"
        return result
    chars = decode_characters(raw)
    result.update(status="experimental", character_count=count, characters=chars,
                  character_codes=list(raw))
    marker = data[0x359C]
    if not marker:
        return result
    pos = 0x359D
    variants = {}
    entries = []
    seen_indices = set()
    seen_labels = set()
    for _ in range(marker - 1):
        if pos + 4 > len(data) or data[pos] != 2:
            return result
        code = data[pos + 1]
        index = data[pos + 3]
        try:
            char = bytes((code,)).decode("cp1252")
        except UnicodeDecodeError:
            return result
        number = data[pos + 2] - 48
        if char not in chars or not 1 <= number <= 9 or index in seen_indices:
            return result
        if (char, number) in seen_labels:
            return result
        seen_labels.add((char, number))
        seen_indices.add(index)
        entries.append({"character": char, "number": number, "code": code, "index": index})
        variants[char] = variants.get(char, 0) + 1
        pos += 4
    result.update(variant_status="experimental", variant_count=len(entries),
                  variants=variants, glyph_count=count + len(entries),
                  variant_entries=entries)
    return result
