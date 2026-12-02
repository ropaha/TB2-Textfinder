"""Privacy-first aggregate diagnostics; no source paths or document text exported."""
from collections import Counter
from pathlib import Path
from threading import Event
import hashlib
import json
import zipfile
import os
import tempfile

from tb2.counter import counter_lines, SPACE_CODE
from tb2.metadata import extract_metadata
from tb2.scanner import discover_files
from tb2.version import APP_VERSION
from tb2 import muster, counter, metadata, jpeg_fast, scanner


def analyze(root, stop=None, progress=None, *, details=None):
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(root)
    stop = stop if stop is not None else Event()
    errors = Counter()
    paths, directories = discover_files(
        root, True, stop, lambda exc: errors.update(["directory_error"]))
    formats = {}
    totals = Counter()
    for index, path in enumerate(paths, 1):
        if stop.is_set():
            break
        totals["processed"] += 1
        try:
            data = path.read_bytes()
            meta = extract_metadata(data)
            key = meta["file_version"] or "unknown"
            group = formats.setdefault(key, Counter())
            group["files"] += 1
            lines, warnings = counter_lines(data, "fast")
            chars = sum(sum(c != SPACE_CODE for c in glyphs) for _, glyphs in lines)
            group["characters"] += chars
            group["lines"] += len(lines)
            group["with_warnings"] += bool(warnings)
            group["without_lines"] += not lines
            totals["characters"] += chars
            totals["lines"] += len(lines)
            totals["with_warnings"] += bool(warnings)
            totals["without_lines"] += not lines
            if details is not None and (warnings or not lines):
                details.append((str(path.absolute()), key, chars, len(lines), bool(warnings)))
        except OSError:
            errors["read_error"] += 1
        except Exception:
            errors["analysis_error"] += 1
        if progress:
            progress(index, len(paths))
    return {
        "schema": 1,
        "analyzer_version": APP_VERSION,
        "mode": "fast",
        "parser_hashes": {m.__name__: hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
                          for m in (muster, counter, metadata, jpeg_fast, scanner)},
        "complete": not stop.is_set() and not errors and totals["processed"] == len(paths),
        "discovered": len(paths),
        "directories": directories,
        "totals": dict(totals),
        "formats": {key: dict(value) for key, value in formats.items()},
        "errors": dict(errors),
    }


def export_report(report, destination, *, overwrite=False):
    """Write a ZIP; replace an existing destination only when authorized."""
    if not overwrite:
        with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("summary.json", json.dumps(report, ensure_ascii=True, indent=2))
        return
    destination = Path(destination)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("summary.json", json.dumps(report, ensure_ascii=True, indent=2))
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
