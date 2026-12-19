from tools.translations import extract_catalog


def test_extract_markers(tmp_path):
    source = tmp_path / "Signum_example.py"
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


def test_template_check(tmp_path):
    from tools.translations import check_template, save_po

    source = tmp_path / "Signum_example.py"
    source.write_text('tr("Öffnen")\n', encoding="utf-8")
    path = tmp_path / "messages.pot"
    catalog = extract_catalog(tmp_path)
    assert not check_template(path, catalog)
    save_po(path, catalog)
    assert check_template(path, extract_catalog(tmp_path))
    first = path.read_bytes()
    save_po(path, extract_catalog(tmp_path))
    assert path.read_bytes() == first
    source.write_text('tr("Schließen")\n', encoding="utf-8")
    assert not check_template(path, extract_catalog(tmp_path))


def test_named_placeholders():
    from babel.messages.catalog import Catalog
    from tools.translations import placeholder_errors

    catalog = Catalog(locale="en")
    catalog.add("Datei {path}: {count}", "File {path}: {count}")
    assert list(placeholder_errors(catalog)) == []
    catalog.get("Datei {path}: {count}").string = "File {path}"
    assert list(placeholder_errors(catalog))
