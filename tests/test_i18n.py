import gettext
from unittest.mock import Mock

import pytest

from tb2 import i18n


@pytest.fixture(autouse=True)
def reset_language():
    i18n.set_language()
    yield
    i18n.set_language()


def test_german_default(monkeypatch):
    monkeypatch.setenv("LANGUAGE", "en")
    assert i18n.get_language() == "de"
    assert i18n._("Schließen") == "Schließen"
    assert i18n.ngettext("Datei", "Dateien", 1) == "Datei"
    assert i18n.ngettext("Datei", "Dateien", 0) == "Dateien"
    assert i18n.set_language("de-DE") == "de"


def test_missing_catalog_falls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(i18n, "LOCALE_DIR", tmp_path)
    assert i18n.set_language("en") == "de"
    assert i18n._("Öffnen") == "Öffnen"


def test_explicit_catalog_and_stable_import(monkeypatch):
    translate = i18n._
    catalog = Mock(spec=gettext.NullTranslations)
    catalog.gettext.side_effect = lambda text: {"Schließen": "Close"}.get(text, text)
    catalog.ngettext.return_value = "Files"
    load = Mock(return_value=catalog)
    monkeypatch.setattr(gettext, "translation", load)
    assert i18n.set_language("en-US") == "en_US"
    load.assert_called_once_with("messages", localedir=i18n.LOCALE_DIR, languages=["en_US"])
    assert translate("Schließen") == "Close"
    assert translate("Öffnen") == "Öffnen"
    assert i18n.ngettext("Datei", "Dateien", 2) == "Files"
    catalog.ngettext.assert_called_once_with("Datei", "Dateien", 2)
    i18n.set_language()
    assert translate("Schließen") == "Schließen"
