"""Font replacement hints and explicitly confirmed, non-overwriting copies."""
import hashlib
import os
import shutil
from pathlib import Path, PureWindowsPath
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



def _reserved_windows_name(name):
    if hasattr(os.path, "isreserved"):
        return os.path.isreserved(name)
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(name)
    return PureWindowsPath(name).is_reserved()


def repair_target(root, source, reference):
    root = Path(root).resolve()
    source = Path(source).resolve(strict=True)
    if not source.is_relative_to(root) or not source.is_file():
        raise ValueError("Quelle liegt außerhalb des Ressourcenkatalogs.")
    suffix = source.suffix
    if suffix.upper() not in (".FNT", ".FN2", ".FN3"):
        raise ValueError("Ungültiges Schriftformat.")
    ref = PureWindowsPath(reference)
    if ref.drive or ref.root or not ref.parts or any(
        p in (".", "..") or p.endswith((" ", ".")) or
        re.search(r'[<>:"/\\|?*\x00-\x1f]', p) or _reserved_windows_name(p)
        for p in ref.parts
    ):
        raise ValueError("Ungültiger relativer Schriftpfad.")
    parts = source.relative_to(root).parts[:-1]
    if root.name.casefold() == "fnt":
        base = root
    else:
        indices = [i for i, p in enumerate(parts) if p.casefold() == "fnt"]
        if len(indices) != 1:
            raise ValueError("Schriftwurzel FNT nicht eindeutig bestimmbar.")
        base = root.joinpath(*parts[:indices[0]+1])
    if ref.parts[0].casefold() == "fnt":
        ref = PureWindowsPath(*ref.parts[1:])
    if not ref.name:
        raise ValueError("Schriftname fehlt.")
    if ref.suffix.upper() in (".FNT", ".FN2", ".FN3") and ref.suffix.upper() != suffix.upper():
        raise ValueError("Quell- und Zielformat unterscheiden sich.")
    leaf = ref.name if ref.suffix.upper() == suffix.upper() else ref.name + suffix
    target = base.joinpath(*ref.parts[:-1], leaf)
    if not target.resolve().is_relative_to(base.resolve()):
        raise ValueError("Ziel liegt außerhalb des Schriftordners.")
    return target


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_font(source, target, expected_hash):
    source, target = Path(source), Path(target)
    if not expected_hash or file_hash(source) != expected_hash:
        raise ValueError("Quelle stimmt nicht mehr mit dem Ressourcenkatalog überein.")
    target.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with target.open("xb") as dst:
            created = True
            with source.open("rb") as src:
                shutil.copyfileobj(src, dst)
        if file_hash(target) != expected_hash or file_hash(source) != expected_hash:
            raise OSError("Prüfsummenvergleich fehlgeschlagen.")
    except Exception:
        if created:
            target.unlink()
        raise
    return {"name": target.name, "size": target.stat().st_size, "sha256": expected_hash}


def grouped_font_candidates(catalog, reference):
    """Keep one representative per known hash and format, preferring matching folders."""
    def folder_score(entry):
        wanted = PureWindowsPath(reference).parts[:-1]
        actual = PureWindowsPath(entry["path"]).parts[:-1]
        score = 0
        for a, b in zip(reversed(wanted), reversed(actual)):
            if a.casefold() != b.casefold():
                break
            score += 1
        return score
    groups = {}
    for entry in font_candidates(catalog, reference):
        digest = entry.get("sha256")
        key = (digest or entry["path"], PureWindowsPath(entry["path"]).suffix.casefold())
        groups.setdefault(key, []).append(entry)
    result = []
    for entries in groups.values():
        best = max(entries, key=lambda e: ({"Gleicher Name": 3, "Namensvariante": 2, "Ähnlicher Name": 1}.get(e["reason"], 0), folder_score(e), -len(PureWindowsPath(e["path"]).parts)))
        result.append(dict(best, copies=len(entries)))
    return result
