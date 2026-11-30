"""Read-only font replacement hints; never infer a missing file's hash."""
import ntpath
import re
from difflib import SequenceMatcher


def font_candidates(catalog, reference):
    def stem(name):
        return ntpath.splitext(ntpath.basename(name))[0].casefold()
    def normalized(name):
        return re.sub(r"[_ -]\d+$", "", stem(name))
    target = stem(reference)
    entries = [e for ext in ("FNT", "FN2", "FN3")
               for e in catalog.get("resources", {}).get(ext, [])
               if isinstance(e, dict) and isinstance(e.get("name"), str)
               and isinstance(e.get("path"), str)]
    ranked = []
    for e in entries:
        name = stem(e["name"])
        score = SequenceMatcher(None, target, name).ratio()
        if name == target:
            rank = 3
        elif normalized(e["name"]) == normalized(reference):
            rank = 2
        elif score >= .78:
            rank = 1
        else:
            continue
        ranked.append((rank, score, e))
    ranked.sort(key=lambda x: (-x[0], -x[1], x[2]["path"].casefold()))
    hashes = {e.get("sha256") for _, _, e in ranked if e.get("sha256")}
    result = []
    seen = set()
    for rank, _, e in ranked:
        if e["path"] not in seen:
            result.append(dict(e, reason={3:"Gleicher Name", 2:"Namensvariante", 1:"Ähnlicher Name"}[rank]))
            seen.add(e["path"])
    for e in entries:
        if e.get("sha256") in hashes and e["path"] not in seen:
            result.append(dict(e, reason="SHA256-identisch mit Kandidat"))
            seen.add(e["path"])
    return result
