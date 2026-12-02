"""Local review decisions, never included in diagnostic exports."""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from tb2.settings import settings_path
from tb2.ignore import path_key, fingerprint

def review_path():
    return settings_path().with_name("analyzer_ignored.json")

def load():
    try:
        data = json.loads(review_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict) or not all(isinstance(v, dict) and isinstance(v.get("sha256"), str) for v in data.values()):
        raise ValueError("Ungültige Prüfliste.")
    return data

def matching(data, path, digest):
    return bool(digest and data.get(path_key(path), {}).get("sha256") == digest)

def toggle(path, digest, checked, root):
    data = load()
    target = review_path().resolve()
    root = Path(root).resolve()
    if root == target or root in target.parents:
        raise ValueError("Prüfliste darf nicht im Quellordner liegen.")
    if checked:
        if not digest or fingerprint(path) != digest:
            raise ValueError("Datei wurde verändert. Bitte erneut analysieren.")
        data[path_key(path)] = {"sha256": digest, "date": datetime.now(timezone.utc).isoformat(), "reason": "no_text"}
    else:
        data.pop(path_key(path), None)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as f:
            temporary = Path(f.name)
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return data
