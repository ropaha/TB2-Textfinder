"""Independent, conservative catalog comparison of explicit resource paths."""
import hashlib
import json
import re

from tb2.resource_paths import classify_resource_name

_PATH = re.compile(rb"(?:[A-Za-z]:\\)?(?:[A-Za-z0-9_\x80-\xff .#-]+\\)+[A-Za-z0-9_\x80-\xff .#-]+\.(?:FNT|FN2|FN3|ORN|BAU|STN)", re.I)


def resource_references(data):
    """Only length-prefixed explicit paths outside recognized JPEG streams."""
    from tb2.jpeg_fast import jpeg_ranges
    spans = jpeg_ranges(data)
    result = set()
    for match in _PATH.finditer(data):
        start, end = match.span()
        # A regex can consume preceding printable binary bytes. Require
        # the exact stored length, not a substring of a longer field.
        candidates = [p for p in range(max(start, end - 255, 1), end)
                      if data[p - 1] == end - p and _PATH.fullmatch(data[p:end])]
        if len(candidates) != 1:
            continue
        start = candidates[0]
        if any(start < b and end > a for a, b in spans):
            continue
        result.add(data[start:end].decode("latin-1"))
    return sorted(result, key=lambda x: (x.casefold(), x))


class ResourceIndex:
    def __init__(self, catalog):
        self.entries = {}
        self.digest = None
        self.complete = False
        if not isinstance(catalog, dict) or catalog.get("schema") != 2:
            return
        groups = catalog.get("resources")
        if not isinstance(groups, dict):
            return
        self.digest = hashlib.sha256(json.dumps(catalog, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.complete = catalog.get("errors") == [] and all(
            isinstance(groups.get(ext), list) for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN"))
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

    def check(self, data):
        references = []
        for path in resource_references(data):
            kind, name, ext = classify_resource_name(path)
            matches = self.entries.get((name + "." + ext).casefold(), [])
            if len(matches) == 1:
                status = "found"
            elif len(matches) > 1:
                status = "ambiguous"
            else:
                status = "not_in_catalog" if self.complete else "unknown"
            references.append({"path": path, "kind": kind, "status": status})
        return references
