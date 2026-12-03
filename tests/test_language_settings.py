import gettext
import json
from unittest.mock import Mock

import pytest

from tb2 import i18n, settings


@pytest.fixture(autouse=True)
def reset_language():
    i18n.set_language()
    yield
    i18n.set_language()


@pytest.mark.parametrize("data", [{}, {"language": None}, {"language": 1},
                                  {"language": "fr-FR"}, {"language": "de-DE"}])
def test_default_language(monkeypatch, tmp_path, data):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    monkeypatch.setenv("LANGUAGE", "en")
    assert i18n.initialize_language() == "de"


def test_english_setting(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    settings.save_option("language", "en-US")
    settings.save_option("search_mode", "fast")
    load = Mock(return_value=gettext.NullTranslations())
    monkeypatch.setattr(gettext, "translation", load)
    assert i18n.initialize_language() == "en_US"
    load.assert_called_once_with("messages", localedir=i18n.LOCALE_DIR, languages=["en_US"])
    assert settings.load_settings()["language"] == "en-US"


def test_missing_english_catalog(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    monkeypatch.setattr(i18n, "LOCALE_DIR", tmp_path)
    settings.save_option("language", "en-US")
    assert i18n.initialize_language() == "de"
    assert settings.load_settings()["language"] == "en-US"
