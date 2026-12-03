from tb2.settings_dialog import changed_options, language_choices


def test_language_choices_keeps_saved_language():
    choices = language_choices("fr-FR", ["de", "en"])
    assert set(choices.values()) == {"de", "en", "fr-FR"}
    assert choices["Français (fr-FR)"] == "fr-FR"


def test_changed_options_only_saves_edited_known_fields():
    assert changed_options(
        {"language": "de-DE", "recursive": True, "search_mode": "fast"},
        {"language": "de-DE", "recursive": False, "unknown": 1},
    ) == {"recursive": False}
