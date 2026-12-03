import gettext
from pathlib import Path

from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po


ROOT = Path(__file__).resolve().parents[1]


def test_english_catalog_complete(tmp_path):
    with (ROOT / "locales/messages.pot").open("rb") as stream:
        template = read_po(stream)
    with (ROOT / "locales/en/LC_MESSAGES/messages.po").open("rb") as stream:
        english = read_po(stream, locale="en")
    expected = {(m.id, m.context) for m in template if m.id}
    actual = {(m.id, m.context) for m in english if m.id}
    assert actual == expected
    assert not english.fuzzy
    assert all(m.string and not m.fuzzy for m in english if m.id)
    assert not list(english.check())
    path = tmp_path / "en/LC_MESSAGES/messages.mo"
    path.parent.mkdir(parents=True)
    with path.open("wb") as stream:
        write_mo(stream, english)
    translation = gettext.translation("messages", localedir=tmp_path, languages=["en_US"])
    assert translation.gettext("Schließen") == "Close"
    assert translation.gettext("Suchen") == "Search"
    assert translation.gettext("Zu prüfende Dateien") == "Files to review"
