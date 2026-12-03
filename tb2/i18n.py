"""Shared translation interface; German source strings are the fallback."""

import gettext
from pathlib import Path
import sys


DEFAULT_LANGUAGE = "de"
DOMAIN = "messages"
LOCALE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "locales"

_language = DEFAULT_LANGUAGE
_translation = gettext.NullTranslations()


def set_language(language=DEFAULT_LANGUAGE):
    """Select a language explicitly, falling back to German without a catalog."""
    global _language, _translation
    language = language.strip().replace("-", "_") or DEFAULT_LANGUAGE
    if language.split("_", 1)[0].lower() == DEFAULT_LANGUAGE:
        translation = gettext.NullTranslations()
        language = DEFAULT_LANGUAGE
    else:
        try:
            translation = gettext.translation(DOMAIN, localedir=LOCALE_DIR,
                                              languages=[language])
        except FileNotFoundError:
            translation = gettext.NullTranslations()
            language = DEFAULT_LANGUAGE
    _translation = translation
    _language = language
    return _language


def get_language():
    """Return the active language, not the operating system language."""
    return _language


def _(message):
    """Translate a German source string using the current catalog."""
    return _translation.gettext(message)


def ngettext(singular, plural, number):
    """Translate a message with the catalog's plural rules."""
    return _translation.ngettext(singular, plural, number)


def N_(message):
    """Mark a source string for extraction without translating it yet."""
    return message


def initialize_language():
    """Load the shared language preference before constructing the GUI."""
    from tb2.settings import load_option
    language = load_option("language", "de-DE")
    # Only supported settings are accepted; never interpret arbitrary paths.
    if language not in ("de-DE", "en-US"):
        language = "de-DE"
    return set_language(language)
