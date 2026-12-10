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
        assert settings.json.loads(path.read_text(encoding="utf-8")) == {
            "signum_root": expected,
        }
        assert settings.save_option("signum_root", "new")
        assert settings.load_option("signum_root", "") == "new"
        assert settings.json.loads(path.read_text(encoding="utf-8")) == {
            "signum_root": "new",
        }


def test_failed_migration_keeps_original_file(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    old = {"analyzer_resource_root": "analyzer", "future_key": 42}
    path.write_text(settings.json.dumps(old), encoding="utf-8")

    def fail(*args):
        raise OSError("test failure")

    monkeypatch.setattr(settings.os, "replace", fail)
    assert settings.load_settings() == {"signum_root": "analyzer", "future_key": 42}
    assert settings.json.loads(path.read_text(encoding="utf-8")) == old
    assert list(tmp_path.iterdir()) == [path]


def test_export_folder_migrates_legacy_json_folder(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    for old, expected in [
        ({"regression_json_folder": "json"}, "json"),
        ({"export_folder": "export", "regression_json_folder": "json"}, "export"),
        ({"export_folder": "", "regression_json_folder": "json"}, "json"),
    ]:
        path.write_text(settings.json.dumps({**old, "future_key": 42}), encoding="utf-8")
        assert settings.dialog_settings()["export_folder"] == expected
        assert settings.json.loads(path.read_text(encoding="utf-8")) == {
            "export_folder": expected, "future_key": 42,
        }


def test_last_folder_migrates_legacy_folder(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    for old, expected in [
        ({"folder": "old"}, "old"),
        ({"folder": "old", "last_folder": "new"}, "new"),
        ({"folder": "old", "last_folder": ""}, ""),
    ]:
        path.write_text(settings.json.dumps({**old, "future_key": 42}), encoding="utf-8")
        assert settings.load_last_folder() == expected
        assert settings.dialog_settings()["last_folder"] == expected
        assert settings.json.loads(path.read_text(encoding="utf-8")) == {
            "last_folder": expected, "future_key": 42,
        }


def test_obsolete_search_mode_is_removed(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    path.write_text(settings.json.dumps({"search_mode": "full", "recursive": False}), encoding="utf-8")
    assert settings.load_settings() == {"recursive": False}
    assert settings.json.loads(path.read_text(encoding="utf-8")) == {"recursive": False}
    assert "search_mode" not in settings.dialog_settings()
