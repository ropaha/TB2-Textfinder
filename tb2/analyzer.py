"""Local aggregate analysis and review candidates."""
from collections import Counter
from pathlib import Path
from threading import Event
import hashlib

from tb2.counter import counter_lines, count_characters
from tb2.metadata import extract_metadata
from tb2.scanner import discover_files
from tb2.version import APP_VERSION
from tb2.analyzer_resources import inventory_resources, check_resources
from tb2.resource_validation import ResourceIndex
from tb2.i18n import N_


WARNING_LABELS = {
    "unknown_font_format": N_("Kein bekanntes Schriftformat"),
    "incomplete_historical_line": N_("Historische Zeile unvollständig"),
    "safety_limit": N_("Sicherheitslimit erreicht"),
    "unknown_structure": N_("Unbekannte Struktur"),
    "other": N_("Sonstige Warnung"),
}


def warning_code(message):
    if message.startswith("Kein bekanntes Schriftformat gefunden:"):
        return "unknown_font_format"
    if message.endswith(": historische Zeile unvollstaendig."):
        return "incomplete_historical_line"
    if message.endswith(": Sicherheitslimit erreicht; moeglicherweise unvollstaendig."):
        return "safety_limit"
    if message.endswith(": unbekannte Struktur, nicht gezaehlt."):
        return "unknown_structure"
    return "other"


def analyze(root, stop=None, progress=None, *, details=None, fingerprints=None, resource_root=None, resource_details=None):
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(root)
    stop = stop if stop is not None else Event()
    errors = Counter()
    paths, directories = discover_files(
        root, True, stop, lambda exc: errors.update(["directory_error"]))
    inventory = inventory_resources(resource_root, stop) if resource_root is not None else None
    index_resources = ResourceIndex(inventory) if inventory is not None else None
    resource_counts = Counter()
    formats = {}
    totals = Counter()
    warning_counts = Counter()
    format_warning_counts = {}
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
            from tb2.jpeg_fast import jpeg_ranges
            spans = jpeg_ranges(data)
            lines, warnings = counter_lines(data, "fast", spans=spans)
            if index_resources is not None:
                for ref in check_resources(index_resources, inventory, data, [font for font, _ in lines], warnings, spans=spans):
                    resource_counts[ref["status"]] += 1
                    if resource_details is not None and ref["status"] not in ("found", "system_font"):
                        resource_details.append((str(path.absolute()), ref))
            chars = count_characters(lines)
            group["characters"] += chars
            group["lines"] += len(lines)
            group["with_warnings"] += bool(warnings)
            group["without_lines"] += not lines
            totals["characters"] += chars
            totals["lines"] += len(lines)
            totals["with_warnings"] += bool(warnings)
            totals["without_lines"] += not lines
            codes = tuple(sorted({warning_code(w) for w in warnings}))
            warning_counts.update(codes)
            if codes:
                format_warning_counts.setdefault(key, Counter()).update(codes)
            if details is not None and (warnings or not lines):
                details.append((str(path.absolute()), key, chars, len(lines), bool(warnings), codes))
                if fingerprints is not None:
                    fingerprints[str(path.absolute())] = hashlib.sha256(data).hexdigest()
        except OSError:
            errors["read_error"] += 1
        except Exception:
            errors["analysis_error"] += 1
        if progress:
            progress(index, len(paths))
    return {
        "schema": 2,
        "analyzer_version": APP_VERSION,
        "mode": "fast",
        "complete": not stop.is_set() and not errors and totals["processed"] == len(paths),
        "discovered": len(paths),
        "directories": directories,
        "totals": dict(totals),
        "formats": {key: dict(value) for key, value in formats.items()},
        "warning_counts": dict(warning_counts),
        "format_warning_counts": {key: dict(counts) for key, counts in format_warning_counts.items()},
        "errors": dict(errors),
        "resource_counts": dict(resource_counts),
        "resource_errors": inventory["errors"] if inventory is not None else [],
        "resource_checked": inventory is not None,
    }

