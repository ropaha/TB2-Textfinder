"""Shared per-user settings for the Signum Textfinder tools."""
import json
import logging
import os
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

def settings_path():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config") / "Signum Textfinder" / "TB2-Textfinder.json"

def _read_settings():
    path = settings_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        legacy = path.parent.parent / "SignumRegressiontester" / "settings.json"
        try:
            data = json.loads(legacy.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
    except (OSError, ValueError):
        data = {}
    return data if isinstance(data, dict) else {}


def load_settings():
    data = _read_settings()
    migrated = migrate_directory_settings(data)
    if migrated != data:
        _write_settings(migrated)
    return migrated


def migrate_directory_settings(data):
    """Consolidate legacy directory keys, preferring the Analyzer root and export folder."""
    result = dict(data)
    legacy_folder = result.pop("folder", None)
    if not isinstance(result.get("last_folder"), str) and isinstance(legacy_folder, str):
        result["last_folder"] = legacy_folder
    if not isinstance(result.get("signum_root"), str):
        for key in ("analyzer_resource_root", "resource_folder"):
            value = result.get(key)
            if isinstance(value, str) and value.strip():
                result["signum_root"] = value
                break
    for key in ("analyzer_resource_root", "resource_folder"):
        result.pop(key, None)
    legacy_export = result.pop("regression_json_folder", None)
    if not isinstance(result.get("export_folder"), str) or not result["export_folder"].strip():
        if isinstance(legacy_export, str) and legacy_export.strip():
            result["export_folder"] = legacy_export
    return result

def load_last_folder():
    folder = load_settings().get("last_folder", "")
    return folder if isinstance(folder, str) else ""

def remember_last_folder(folder):
    remember_directory("last_folder", folder)

def load_export_folder():
    folder = load_settings().get("export_folder", "")
    return folder if isinstance(folder, str) and folder and Path(folder).is_dir() else ""

def remember_export_folder(folder):
    remember_directory("export_folder", folder)

def remember_directory(key, folder):
    try:
        folder = Path(folder).resolve()
        path = settings_path().resolve()
        if not folder.is_dir():
            logger.warning("Settings directory does not exist: %s", folder)
            return
        if key == "last_folder" and (path == folder or folder in path.parents):
            logger.warning("Refusing settings ancestor as scan directory: %s", folder)
            return
        save_option(key, str(folder))
    except (OSError, ValueError):
        logger.exception("Could not remember directory for %s", key)

def load_option(key, default):
    value = load_settings().get(key, default)
    if type(value) is not type(default):
        return default
    if key == "search_mode" and value not in ("fast", "full"):
        return default
    return value

def bind_option(variable, key):
    variable.trace_add("write", lambda *_: save_option(key, variable.get()))

def save_option(key, value):
    return save_options({key: value})


def save_options(values):
    """Merge settings and replace the JSON file in one atomic write."""
    data = migrate_directory_settings(_read_settings())
    data.update(values)
    return _write_settings(migrate_directory_settings(data))


def _write_settings(data):
    path = settings_path()
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".settings-", suffix=".tmp", delete=False) as f:
            temporary = Path(f.name)
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
        return True
    except (OSError, ValueError):
        logger.exception("Could not save settings to %s", path)
        return False
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

# Shared defaults for the settings dialog; existing callers retain their defaults.
SETTINGS_DEFAULTS = {
    "last_folder": "",
    "case_sensitive": False,
    "whole_word": True,
    "recursive": True,
    "search_mode": "fast",
    "export_folder": "",
    "signum_root": "",
    "analyzer_include_ignored": False,
    "analyzer_resource_enabled": False,
    "language": "de-DE",
}


def dialog_settings():
    """Read a consistent snapshot with validated types and defaults."""
    data = load_settings()
    result = {}
    for key, default in SETTINGS_DEFAULTS.items():
        value = data.get(key, default)
        if type(value) is not type(default):
            value = default
        if key == "search_mode" and value not in ("fast", "full"):
            value = default
        result[key] = value
    return result
