"""Read optional SignumNext installation information."""
try:
    import winreg
except ImportError:
    winreg = None


def signum_version():
    """Return the registered version, or an empty string if unavailable."""
    if winreg is None:
        return ""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\ZSS\Versions\SignumNext"
        ) as key:
            value, kind = winreg.QueryValueEx(key, "Version")
        return value.strip() if kind == winreg.REG_SZ and isinstance(value, str) else ""
    except OSError:
        return ""
