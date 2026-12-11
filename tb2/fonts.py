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
                  variant_scope="stored_entries", reason=None,
                  stored_variant_count=None, variant_encoding=None,
                  unassigned_variant_entries=None)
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
    raw_entries = []
    seen_indices = set()
    seen_labels = set()
    for _ in range(marker - 1):
        if pos + 4 > len(data) or data[pos] != 2:
            return result
        code, digit, index = data[pos + 1:pos + 4]
        number = digit - 48
        if not 1 <= number <= 9 or index in seen_indices or (code, number) in seen_labels:
            return result
        seen_indices.add(index)
        seen_labels.add((code, number))
        raw_entries.append({"code": code, "number": number, "index": index})
        pos += 4
    result["stored_variant_count"] = len(raw_entries)

    def assign(encoding):
        assigned, unassigned = [], []
        for entry in raw_entries:
            raw_code = bytes((entry["code"],))
            try:
                char = decode_characters(raw_code) if encoding == "cp850" else raw_code.decode(encoding)
            except UnicodeDecodeError:
                char = None
            if char is not None and char in chars:
                assigned.append(dict(entry, character=char))
            else:
                unassigned.append(entry)
        return assigned, unassigned

    dos, win = assign("cp850"), assign("cp1252")
    # Prefer the encoding with more matches only if shared matches agree.
    d = {e["index"]: e["character"] for e in dos[0]}
    w = {e["index"]: e["character"] for e in win[0]}
    if any(d[i] != w[i] for i in d.keys() & w.keys()) or (
            d != w and len(d) == len(w)):
        result.update(variant_encoding="ambiguous", unassigned_variant_entries=raw_entries)
        return result
    if dos == win:
        encoding, (entries, unassigned) = "indistinguishable", dos
    elif len(d) > len(w):
        encoding, (entries, unassigned) = "cp850", dos
    else:
        encoding, (entries, unassigned) = "cp1252", win
    variants = {}
    labels = set()
    for entry in entries:
        char = entry["character"]
        label = (char, entry["number"])
        if label in labels:
            return result
        labels.add(label)
        variants[char] = variants.get(char, 0) + 1
    result.update(variant_status="partial" if unassigned else "experimental",
                  variant_count=len(entries), variants=variants,
                  glyph_count=count + len(entries), variant_entries=entries,
                  variant_encoding=encoding, unassigned_variant_entries=unassigned)
    return result
