from datetime import timedelta, timezone

from tb2 import formatting


def test_german_number_format(monkeypatch):
    monkeypatch.setattr(formatting, "get_language", lambda: "de")
    assert formatting.format_number(14542) == "14.542"
    assert formatting.format_number(301.65, 2) == "301,65"


def test_english_number_format(monkeypatch):
    monkeypatch.setattr(formatting, "get_language", lambda: "en_US")
    assert formatting.format_number(14542) == "14,542"
    assert formatting.format_number(301.65, 2) == "301.65"


def test_catalog_datetime(monkeypatch):
    stamp = "2026-12-03T09:08:17.782956+00:00"
    tz = timezone(timedelta(hours=1))
    monkeypatch.setattr(formatting, "get_language", lambda: "de")
    assert formatting.format_datetime(stamp, tz=tz) == "03.12.2026 10:08:17"
    monkeypatch.setattr(formatting, "get_language", lambda: "en_US")
    assert formatting.format_datetime(stamp, tz=tz) == "12/03/2026 10:08:17 AM"


def test_legacy_datetime(monkeypatch):
    monkeypatch.setattr(formatting, "get_language", lambda: "de")
    assert formatting.format_datetime("unbekannt") == "unbekannt"
    assert formatting.format_datetime("2026-12-03T09:08:17") == "03.12.2026 09:08:17"
