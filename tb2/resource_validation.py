"""Independent, conservative catalog comparison of explicit resource paths."""
import hashlib
import json
import re
import ntpath
from tb2.version import RESOURCE_SCHEMA_VERSION

from tb2.resource_paths import (
    CATALOG_EXTENSIONS, FONT_EXTENSIONS, RESOURCE_SUFFIX_PATTERN, classify_resource_name,
)

_PATH = re.compile(rb"(?:[A-Za-z]:\\)?(?:[A-Za-z0-9_\x80-\xff .#-]+\\)+[A-Za-z0-9_\x80-\xff .#-]+\." + RESOURCE_SUFFIX_PATTERN, re.I)


def resource_references(data, *, spans=None):
    """Only length-prefixed explicit paths outside recognized JPEG streams."""
    from tb2.jpeg_fast import jpeg_ranges
    if spans is None:
        spans = jpeg_ranges(data)
    result = set()
    # Search fixed suffixes first. A length-prefixed field cannot exceed
    # 255 bytes; never run the path regex over an unbounded binary stream.
    for match in re.finditer(rb"\." + RESOURCE_SUFFIX_PATTERN, data, re.I):
        end = match.end()
        if any(match.start() < b and end > a for a, b in spans):
            continue
        candidates = [p for p in range(max(1, end - 255), match.start())
                      if data[p - 1] == end - p and _PATH.fullmatch(data[p:end])]
        if len(candidates) != 1:
            continue
        start = candidates[0]
        if any(start < b and end > a for a, b in spans):
            continue
        # SignumNext displays explicit resource paths using Windows-1252.
        # Preserve undefined CP1252 bytes losslessly rather than dropping a path.
        raw = data[start:end]
        try:
            value = raw.decode("cp1252")
        except UnicodeDecodeError:
            value = "".join(bytes([b]).decode("cp1252") if b not in (0x81, 0x8D, 0x8F, 0x90, 0x9D) else chr(b) for b in raw)
        result.add(value)
    return sorted(result, key=lambda x: (x.casefold(), x))


def font_references(data, *, spans=None):
    """Length-prefixed historical font fields with count-bounded glyph evidence.

    Independent of the counter's supported font names; no arbitrary string search.
    """
    from tb2.jpeg_fast import jpeg_ranges
    if spans is None:
        spans = jpeg_ranges(data)
    result = set()
    for match in re.finditer(rb"(?=[A-Za-z][A-Za-z0-9_ .\\()-]{2,89})", data):
        start = match.start()
        if not start or start + 353 > len(data):
            continue
        n = data[start - 1]
        if not 3 <= n <= 90:
            continue
        raw = data[start:start+n]
        if not re.fullmatch(rb"[A-Za-z][A-Za-z0-9_ .\\()-]{2,89}", raw):
            continue
        value = raw.decode("latin-1")
        if classify_resource_name(value) or value.upper().startswith("TTF\\"):
            continue
        count = data[start+285]
        pos = start+343
        if count < 2:
            continue
        for stride in (98, 106):
            end = pos + (count-1)*stride + 10
            if end > len(data) or any(start < b and end > a for a,b in spans):
                continue
            if all(data[q] >= 32 and data[q+1] in (0x7c,0x7d,0x7e,0x7f,0x80,0x81,0x82,0x83,0x84,0x85)
                   and data[q+7:q+10] == b"\x81\x00\x00"
                   for q in range(pos, pos+count*stride, stride)):
                result.add(value)
                break
    return sorted(result, key=str.casefold)


def _parts(path):
    return ntpath.splitdrive(path.replace("/", "\\"))[1].strip("\\").casefold().split("\\")


def _resolve(path, matches):
    if len(matches) <= 1:
        return matches
    parts = _parts(path)
    def score(entry):
        other = _parts(entry.get("path", entry["name"]))
        # Ignore the leaf (extensionless fonts may differ there).
        n = 0
        for a,b in zip(reversed(parts[:-1]), reversed(other[:-1])):
            if a != b:
                break
            n += 1
        return n
    best = max(map(score, matches))
    if best:
        matches = [entry for entry in matches if score(entry) == best]
    hashes = {entry.get("sha256") for entry in matches}
    if len(hashes) == 1 and None not in hashes and "" not in hashes:
        return matches[:1]
    return matches


def _resolve_font(path, matches):
    """Resolve extensionless Signum font names relative to the FNT directory."""
    expected = _parts("FNT\\" + path)
    exact = [
        entry for entry in matches
        if entry.get("path")
        and _parts(ntpath.splitext(entry["path"])[0]) == expected
    ]
    # No basename fallback: a different directory may contain a demo
    # or a different revision of the same font.
    return _resolve(path, exact)


class ResourceIndex:
    def __init__(self, catalog):
        self.entries = {}
        self.digest = None
        self.complete = False
        if not isinstance(catalog, dict) or catalog.get("schema") != RESOURCE_SCHEMA_VERSION:
            return
        groups = catalog.get("resources")
        if not isinstance(groups, dict):
            return
        self.digest = hashlib.sha256(json.dumps(catalog, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.complete = catalog.get("errors") == [] and all(
            isinstance(groups.get(ext), list) for ext in CATALOG_EXTENSIONS)
        for group in groups.values():
            if not isinstance(group, list):
                self.complete = False
                continue
            for entry in group:
                if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
                    self.complete = False
                    continue
                key = entry["name"].casefold()
                self.entries.setdefault(key, []).append(entry)

    def check(self, data, fonts=None, *, fallback=False, spans=None):
        """Reuse validated counter names; retain independent detection for uncertain rows."""
        references = []
        if spans is None:
            from tb2.jpeg_fast import jpeg_ranges
            spans = jpeg_ranges(data)
        explicit = resource_references(data, spans=spans)
        detected = font_references(data, spans=spans) if fonts is None or fallback else []
        paths = {}
        for path in explicit + detected + list(fonts or ()):
            paths.setdefault(path.replace("/", "\\").casefold(), path)
        for path in sorted(paths.values(), key=str.casefold):
            if path.upper().startswith("TTF\\"):
                references.append({"path": path, "kind": "Schrift", "status": "system_font"})
                continue
            resource = classify_resource_name(path)
            if resource:
                kind, name, ext = resource
                matches = self.entries.get((name + "." + ext).casefold(), [])
            else:
                kind = "Schrift"
                name = ntpath.basename(path)
                matches = [entry for ext in FONT_EXTENSIONS
                           for entry in self.entries.get((name + "." + ext).casefold(), [])]
            matches = _resolve(path, matches) if resource else _resolve_font(path, matches)
            if len(matches) == 1:
                status = "found"
            elif len(matches) > 1:
                status = "ambiguous"
            else:
                status = "not_in_catalog" if self.complete else "unknown"
            references.append({"path": path, "kind": kind, "status": status})
        return references
