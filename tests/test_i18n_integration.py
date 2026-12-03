"""Exercise a real compiled catalog without shipping an English translation."""
import json
import threading

import pytest
from babel.messages.catalog import Catalog
from babel.messages.mofile import write_mo

from tb2 import i18n, settings
from tb2.formatting import format_number
from tools import Signum_Regressiontester as regression
from tools import TB2_Negativtester as negative


@pytest.fixture
def english_catalog(tmp_path, monkeypatch):
    directory = tmp_path / "en" / "LC_MESSAGES"
    directory.mkdir(parents=True)
    catalog = Catalog(locale="en")
    for source, target in [
        ("Schließen", "Close"), ("Neue Datei", "New file"),
        ("Prüfen", "Review"), ("Textcounter-Prüfung", "Counter check"),
        ("Keine vollständigen Ressourcendaten in beiden Läufen.", "Incomplete resource data"),
    ]:
        catalog.add(source, target)
    with (directory / "messages.mo").open("wb") as stream:
        write_mo(stream, catalog)
    monkeypatch.setattr(i18n, "LOCALE_DIR", tmp_path)
    i18n.set_language()
    yield
    i18n.set_language()


def test_reference_across_languages(english_catalog, tmp_path, monkeypatch):
    root = tmp_path / "documents"
    root.mkdir()
    (root / "empty.TB2").write_bytes(b"")
    (root / "unknown.TBL").write_bytes(b"unknown")
    monkeypatch.setattr(regression, "load_catalog", lambda: None)
    monkeypatch.setattr(regression, "perf_counter", lambda: 0.0)
    def scan():
        return regression.scan(root, "full", threading.Event(), lambda event: None)
    german = scan()
    reference = tmp_path / "reference.json"
    regression.save_new(reference, root, german)
    assert i18n.set_language("en") == "en"
    assert i18n._("Schließen") == "Close"
    assert regression.category_label("Neue Datei") == "New file"
    assert negative.filter_label("Textcounter-Prüfung") == "Counter check"
    english = scan()
    saved = json.loads(reference.read_text(encoding="utf-8"))
    assert english == saved
    assert regression.compare(saved, english) == []
    assert regression.compare(english, saved) == []
    assert regression.compare_resources(saved, english)["reason"] == (
        "Keine vollständigen Ressourcendaten in beiden Läufen."
    )


def test_diagnostics_and_settings_across_languages(english_catalog, tmp_path, monkeypatch):
    path = tmp_path / "sample.TB2"
    path.write_bytes(b"sample")
    monkeypatch.setattr("tb2.muster.historical_resource_document", lambda data: None)
    monkeypatch.setattr(negative, "counter_lines", lambda *args: ([("FONT", [1] * 1234)], []))
    monkeypatch.setattr(settings, "settings_path", lambda: tmp_path / "settings.json")
    settings.save_option("search_mode", "full")
    german = negative.inspect_counter_file(path)
    assert "1.234" in german[1]
    assert i18n.set_language("en") == "en"
    assert format_number(1234) == "1,234"
    assert negative.inspect_counter_file(path) == german
    assert settings.load_option("search_mode", "fast") == "full"
    assert negative.category_label("Prüfen") == "Review"
