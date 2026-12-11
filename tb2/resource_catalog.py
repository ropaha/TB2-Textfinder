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

EXTENSIONS = CATALOG_EXTENSIONS

def catalog_path():
    return settings_path().with_name("resources.json")

def scan_resources(root, progress=None, *, font_entries=None):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    resources = {ext: [] for ext in EXTENSIONS}
    errors = []
    candidates = list(iter_resource_files(root, EXTENSIONS, errors))
    total = len(candidates)
    if progress:
        progress(0, total)
    for index, (ext, path) in enumerate(candidates, 1):
        try:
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
                     "size": after.st_size, "sha256": digest.hexdigest()}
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
    return {"schema": 2, "resource_root": str(root),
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

def load_catalog():
    try:
        data = json.loads(catalog_path().read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("schema") in (1, 2) and isinstance(data.get("resources"), dict):
            return data
    except (OSError, ValueError):
        pass
    return None


def save_font_catalog(catalog, fonts, path=None):
    path = Path(path) if path is not None else catalog_path().with_name("FNT.json")
    save_catalog(dict(schema=1, experimental=True, resource_root=catalog["resource_root"],
                      created_at=catalog["created_at"], fonts=fonts,
                      errors=catalog["errors"]), path)
