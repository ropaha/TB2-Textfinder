"""Shared recursive discovery of resource files."""
import os
from pathlib import Path


def iter_resource_files(directory, extensions, errors, stop=None):
    """Yield extension and path in the existing deterministic walk order."""
    for folder, dirs, files in os.walk(directory, followlinks=False,
                                       onerror=lambda exc: errors.append(str(exc))):
        if stop is not None and stop.is_set():
            errors.append("Abgebrochen")
            break
        dirs.sort(key=str.casefold)
        for name in sorted(files, key=str.casefold):
            path = Path(folder) / name
            ext = path.suffix[1:].upper()
            if ext in extensions:
                yield ext, path
