"""Language-aware display formatting without changing the process locale."""

from datetime import datetime

from tb2.i18n import get_language


def format_number(value, decimals=0, *, language=None):
    formatted = format(value, f",.{decimals}f")
    if (language or get_language()).split("_", 1)[0].lower() == "en":
        return formatted
    return formatted.translate(str.maketrans(",.", ".,"))


def format_datetime(value, *, tz=None):
    """Display an ISO timestamp in local time, preserving unparseable legacy values."""
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError, TypeError):
        return value
    if stamp.tzinfo is not None:
        stamp = stamp.astimezone(tz)
    if get_language().split("_", 1)[0].lower() == "en":
        hour = stamp.hour % 12 or 12
        period = "AM" if stamp.hour < 12 else "PM"
        return f"{stamp:%m/%d/%Y} {hour:02d}:{stamp:%M:%S} {period}"
    return stamp.strftime("%d.%m.%Y %H:%M:%S")
