"""Optional local inventory; never used to classify TB2 documents."""
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .settings import settings_path
from .fonts import FONT_EXTENSIONS, PREFIX_SIZE, inspect_font
from .resource_inventory import iter_resource_files

from .resource_paths import CATALOG_EXTENSIONS
from .version import RESOURCE_SCHEMA_VERSION

EXTENSIONS = CATALOG_EXTENSIONS

def catalog_path():
    return settings_path().with_name("resources.json")

def scan_resources(root, progress=None, *, font_entries=None, previous=None):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    cached = {}
    if font_entries is None and catalog_is_current(previous) and previous["resource_root"] == str(root) and not previous["errors"]:
        cached = {entry["path"]: entry for group in previous["resources"].values() for entry in group}
    resources = {ext: [] for ext in EXTENSIONS}
    errors = []
    candidates = list(iter_resource_files(root, EXTENSIONS, errors))
    total = len(candidates)
    if progress:
        progress(0, total)
    for index, (ext, path) in enumerate(candidates, 1):
        try:
            relative = path.relative_to(root).as_posix()
            old = cached.get(relative)
            if old is not None:
                stat = path.stat()
                if (old["size"], old["mtime_ns"]) == (stat.st_size, stat.st_mtime_ns):
                    resources[ext].append(old)
                    if progress:
                        progress(index, total)
                    continue
            digest = hashlib.sha256()
            prefix = bytearray() if font_entries is not None and ext in FONT_EXTENSIONS else None
            with path.open("rb") as stream:
                before = os.fstat(stream.fileno())
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
                    if prefix is not None and len(prefix) < PREFIX_SIZE:
                        prefix.extend(block[:PREFIX_SIZE - len(prefix)])
                after = os.fstat(stream.fileno())
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise OSError(f"File changed during scan: {path}")
            entry = {"name": path.name, "path": path.relative_to(root).as_posix(),
                     "size": after.st_size, "mtime_ns": after.st_mtime_ns, "sha256": digest.hexdigest()}
            resources[ext].append(entry)
            if prefix is not None:
                font_entries.append(dict(entry, format=ext, **inspect_font(bytes(prefix), after.st_size)))
        except OSError as exc:
            errors.append(f"{path}: {exc}")
            if font_entries is not None and ext in FONT_EXTENSIONS:
                font_entries.append(dict(path=path.relative_to(root).as_posix(), format=ext,
                                         status="read_error", error=str(exc)))
        if progress:
            progress(index, total)
    return {"schema": RESOURCE_SCHEMA_VERSION, "resource_root": str(root),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "resources": resources, "errors": errors}

def save_catalog(data, path=None):
    path = Path(path) if path is not None else catalog_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".resources-", suffix=".tmp", delete=False) as f:
            temporary = Path(f.name)
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def catalog_is_current(data):
    if not isinstance(data, dict) or data.get("schema") != RESOURCE_SCHEMA_VERSION:
        return False
    if not isinstance(data.get("resource_root"), str) or not isinstance(data.get("created_at"), str):
        return False
    groups = data.get("resources")
    if not isinstance(groups, dict) or set(groups) != set(EXTENSIONS) or not isinstance(data.get("errors"), list):
        return False
    seen = set()
    for ext, entries in groups.items():
        if not isinstance(entries, list):
            return False
        for entry in entries:
            if not isinstance(entry, dict):
                return False
            name, path, digest = (entry.get(key) for key in ("name", "path", "sha256"))
            if not all(isinstance(value, str) and value for value in (name, path, digest)):
                return False
            if (Path(path).is_absolute() or ".." in Path(path).parts
                    or Path(path).name != name or Path(path).suffix[1:].upper() != ext
                    or path in seen or len(digest) != 64
                    or any(char not in "0123456789abcdef" for char in digest)):
                return False
            if type(entry.get("size")) is not int or entry["size"] < 0 or type(entry.get("mtime_ns")) is not int:
                return False
            seen.add(path)
    return True


def load_catalog(path=None):
    try:
        path = Path(path) if path is not None else catalog_path()
        data = json.loads(path.read_text(encoding="utf-8"))
        if catalog_is_current(data):
            return data
    except (OSError, ValueError):
        pass
    return None


def refresh_catalog(root, progress=None, *, path=None, force=False):
    """Rebuild incompatible catalogs; reuse unchanged entries; never save a partial scan."""
    previous = None if force else load_catalog(path)
    data = scan_resources(root, progress, previous=previous)
    if data["errors"]:
        raise OSError("; ".join(data["errors"]))
    if previous is not None and all(data[key] == previous[key] for key in ("resource_root", "resources", "errors")):
        return previous
    save_catalog(data, path)
    return data


def save_font_catalog(catalog, fonts, path=None):
    path = Path(path) if path is not None else catalog_path().with_name("FNT.json")
    save_catalog(dict(schema=1, experimental=True, resource_root=catalog["resource_root"],
                      created_at=catalog["created_at"], fonts=fonts,
                      errors=catalog["errors"]), path)
