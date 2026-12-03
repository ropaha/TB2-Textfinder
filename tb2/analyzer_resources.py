"""Fresh, read-only resource inventory for the standalone Analyzer."""
from pathlib import Path
from tb2.resource_inventory import iter_resource_files

RESOURCE_DIRS = {"FNT": ("FNT", "FN2", "FN3"), "STN": ("STN",),
                 "ORN": ("ORN",), "BAU": ("BAU",)}


def find_resource_root(document_folder):
    """Recognize a TBL ancestor with at least one sibling resource directory."""
    folder = Path(document_folder).resolve()
    for candidate in (folder, *folder.parents):
        if candidate.name.casefold() == "tbl":
            root = candidate.parent
            if any((root / name).is_dir() for name in RESOURCE_DIRS):
                return root
    return None


def inventory_resources(root, stop=None):
    """Return paths and per-directory completeness without reading file contents."""
    root = Path(root).resolve()
    resources = {ext: [] for exts in RESOURCE_DIRS.values() for ext in exts}
    complete = {}
    errors = []
    for name, extensions in RESOURCE_DIRS.items():
        directory = root / name
        failures = []
        if stop is not None and stop.is_set():
            complete[name] = False
            continue
        if not directory.is_dir():
            failures.append(f"{directory}: nicht erreichbar")
        else:
            for ext, path in iter_resource_files(directory, extensions, failures, stop):
                resources[ext].append({"name": path.name,
                                       "path": path.relative_to(root).as_posix()})
        complete[name] = not failures
        errors.extend(failures)
    return {"schema": 2, "resource_root": str(root), "resources": resources,
            "errors": errors, "complete_directories": complete}


def check_resources(index, inventory, data, fonts, warnings, *, spans=None):
    """Distinguish unavailable directories from missing references."""
    kinds = {"Schrift": "FNT", "Stein": "STN", "Ornament": "ORN", "Baustein": "BAU"}
    references = index.check(data, fonts, fallback=bool(warnings), spans=spans)
    for ref in references:
        if ref["status"] in ("unknown", "not_in_catalog"):
            ref["status"] = ("not_in_catalog" if inventory["complete_directories"].get(
                kinds[ref["kind"]], False) else "unknown")
    return references
