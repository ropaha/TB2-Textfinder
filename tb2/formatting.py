"""Language-aware display formatting without changing the process locale."""

from tb2.i18n import get_language


def format_number(value, decimals=0):
    formatted = format(value, f",.{decimals}f")
    if get_language().split("_", 1)[0].lower() == "en":
        return formatted
    return formatted.translate(str.maketrans(",.", ".,"))
