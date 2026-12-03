from tools.translations import extract_catalog


def test_extract_markers(tmp_path):
    source = tmp_path / "TB2_example.py"
    source.write_text(
        '_("Öffnen")\ntr("Schließen")\nN_("Prüfen")\n'
        'ngettext("Datei", "Dateien", 2)\ntr(dynamic)\n',
        encoding="utf-8",
    )
    catalog = extract_catalog(tmp_path)
    assert catalog.get("Öffnen") is not None
    assert catalog.get("Schließen") is not None
    assert catalog.get("Prüfen") is not None
    assert catalog.get("Datei").id == ("Datei", "Dateien")
    assert len(catalog) == 4
