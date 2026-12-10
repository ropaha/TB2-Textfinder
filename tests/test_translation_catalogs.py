import gettext

import pytest
from pathlib import Path

from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("source", sorted((ROOT / "locales").glob("*/LC_MESSAGES/messages.po")))
def test_catalog_complete(tmp_path, source):
    language = source.parent.parent.name
    with (ROOT / "locales/messages.pot").open("rb") as stream:
        template = read_po(stream)
    with source.open("rb") as stream:
        english = read_po(stream, locale=language)
    expected = {(m.id, m.context) for m in template if m.id}
    actual = {(m.id, m.context) for m in english if m.id}
    assert actual == expected
    assert not english.fuzzy
    assert all(m.string and not m.fuzzy for m in english if m.id)
    assert not list(english.check())
    path = tmp_path / language / "LC_MESSAGES/messages.mo"
    path.parent.mkdir(parents=True)
    with path.open("wb") as stream:
        write_mo(stream, english)
    translation = gettext.translation("messages", localedir=tmp_path, languages=[language])
    for message in english:
        if message.id and isinstance(message.id, str) and not message.context:
            assert translation.gettext(message.id) == message.string
