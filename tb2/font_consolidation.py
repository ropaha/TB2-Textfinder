"""Conservative, presentation-only consolidation of identical Signum fonts."""
import ntpath
from collections import defaultdict

from tb2.resource_catalog import catalog_is_current
from tb2.resource_paths import FONT_EXTENSIONS


def group_fonts(counts, catalog):
    """Resolve exact FNT-relative names; never guess from a basename."""
    if not catalog_is_current(catalog) or catalog["errors"]:
        return {font: {font: count} for font, count in counts.items()}
    names = defaultdict(set)
    candidates = defaultdict(list)
    for ext in FONT_EXTENSIONS:
        for entry in catalog["resources"][ext]:
            path = entry["path"].replace("/", "\\")
            if not path.upper().startswith("FNT\\"):
                continue
            name = ntpath.splitext(path[4:])[0].upper()
            digest = entry["sha256"]
            names[name].add(digest)
            candidates[digest].append(name)
    canonical = {}
    for digest, options in candidates.items():
        valid = [name for name in options if names[name] == {digest}]
        if valid:
            canonical[digest] = min(valid, key=lambda name: (name.count("\\"), tuple(part.casefold() for part in name.split("\\")), name))
    result = defaultdict(dict)
    for font, count in counts.items():
        key = font.replace("/", "\\").upper()
        hashes = names.get(key, set())
        target = canonical.get(next(iter(hashes)), font) if len(hashes) == 1 else font
        result[target][font] = count
    return dict(result)


def consolidate_fonts(counts, catalog):
    return {font: sum(members.values()) for font, members in group_fonts(counts, catalog).items()}


def group_labels(groups):
    """Shorten expandable group labels only when the basename is unique."""
    basenames = defaultdict(list)
    for font in groups:
        basenames[ntpath.basename(font).casefold()].append(font)
    return {
        font: ntpath.basename(font)
        if (len(members) > 1 or font not in members)
        and len(basenames[ntpath.basename(font).casefold()]) == 1
        else font
        for font, members in groups.items()
    }
