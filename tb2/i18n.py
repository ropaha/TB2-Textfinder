"""Shared translation interface; German source strings are the fallback."""

import gettext
import re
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
    if not isinstance(language, str) or not re.fullmatch(r"[a-zA-Z]{2,3}(?:[-_][a-zA-Z]{2})?", language.strip()):
        language = DEFAULT_LANGUAGE
    parts = language.strip().replace("-", "_").split("_")
    language = parts[0].lower() + ("_" + parts[1].upper() if len(parts) == 2 else "")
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
    return set_language(language)


def available_languages():
    """Return German and the languages with compiled catalogs."""
    languages = {DEFAULT_LANGUAGE}
    for catalog in LOCALE_DIR.glob("*/LC_MESSAGES/messages.mo"):
        code = catalog.parent.parent.name
        if catalog.is_file() and re.fullmatch(r"[a-z]{2,3}(?:_[A-Z]{2})?", code):
            languages.add(code.replace("_", "-"))
    return sorted(languages)


class LanguageBindings:
    """Refresh presentation callbacks without rebuilding widgets."""

    def __init__(self):
        self.callbacks = []

    def bind(self, callback):
        self.callbacks.append(callback)

    def refresh(self):
        for callback in self.callbacks:
            callback()


class LocalizedText:
    """Keep the original renderer for language-aware status messages."""

    def __init__(self, variable, renderer):
        self.variable = variable
        self.set(renderer)

    def set(self, renderer):
        self.renderer = renderer
        self.refresh()

    def refresh(self):
        self.variable.set(self.renderer())
