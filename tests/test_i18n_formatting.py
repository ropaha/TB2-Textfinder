from tb2 import formatting


def test_german_number_format(monkeypatch):
    monkeypatch.setattr(formatting, "get_language", lambda: "de")
    assert formatting.format_number(14542) == "14.542"
    assert formatting.format_number(301.65, 2) == "301,65"


def test_english_number_format(monkeypatch):
    monkeypatch.setattr(formatting, "get_language", lambda: "en_US")
    assert formatting.format_number(14542) == "14,542"
    assert formatting.format_number(301.65, 2) == "301.65"
