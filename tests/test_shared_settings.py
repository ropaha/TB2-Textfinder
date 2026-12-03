from tb2 import settings


def test_save_options_preserves_unknown_keys(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    assert settings.save_option("future_key", 42)
    assert settings.save_options({"language": "pl-PL", "recursive": False})
    assert settings.load_settings() == {
        "future_key": 42, "language": "pl-PL", "recursive": False,
    }


def test_dialog_settings_validates_types(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "settings_path", lambda: tmp_path / "settings.json")
    assert settings.save_options({"recursive": "false", "search_mode": "invalid"})
    assert settings.dialog_settings() == settings.SETTINGS_DEFAULTS


def test_failed_save_preserves_previous_settings(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    assert settings.save_option("language", "de-DE")

    def fail(*args):
        raise OSError("test failure")

    monkeypatch.setattr(settings.os, "replace", fail)
    assert not settings.save_options({"language": "it-IT"})
    assert settings.load_settings() == {"language": "de-DE"}
    assert list(tmp_path.iterdir()) == [path]


def test_signum_root_migrates_legacy_values(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    for old, expected in [
        ({"resource_folder": "catalog"}, "catalog"),
        ({"analyzer_resource_root": "analyzer"}, "analyzer"),
        ({"resource_folder": "catalog", "analyzer_resource_root": "analyzer"}, "analyzer"),
        ({"resource_folder": "catalog", "analyzer_resource_root": ""}, "catalog"),
        ({"resource_folder": "catalog", "signum_root": ""}, ""),
    ]:
        path.write_text(settings.json.dumps(old), encoding="utf-8")
        assert settings.load_option("signum_root", "") == expected
        assert settings.dialog_settings()["signum_root"] == expected
        assert settings.save_option("signum_root", "new")
        assert settings.load_option("signum_root", "") == "new"
        assert all(settings.load_settings()[k] == v for k, v in old.items()
                   if k != "signum_root")
