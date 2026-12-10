from tb2.settings_dialog import changed_options, language_choices


def test_language_choices_only_lists_installed_languages():
    choices = language_choices("fr-FR", ["de", "en"])
    assert set(choices.values()) == {"de", "en"}
    assert choices["Deutsch"] == "de"


def test_changed_options_only_saves_edited_known_fields():
    assert changed_options(
        {"language": "de-DE", "recursive": True},
        {"language": "de-DE", "recursive": False, "unknown": 1},
    ) == {"recursive": False}


def test_changed_options_ignores_reverted_edits():
    original = {"language": "de-DE", "recursive": True, "last_folder": "TBL"}
    assert changed_options(original, dict(original)) == {}
