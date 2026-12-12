"""Shared error reporting dialog."""
import tkinter as tk
from tkinter import ttk
import webbrowser
import platform
from urllib.parse import urlencode, quote
from tb2.version import APP_VERSION
from tb2.build_identity import info_identity
from tb2.signum_info import signum_version
from tb2.i18n import _
from tb2.window_position import center_window

SUPPORT_EMAIL = "textfinder@hagen.me"
ISSUE_URL = "https://github.com/ropaha/TB2-Textfinder/issues/new?template=bug_report.yml"


def email_url(app_title):
    subject = f"{app_title} {APP_VERSION} – Bug report"
    body = f"{app_title} {APP_VERSION}\n{info_identity()}\nWindows: {platform.version()}\nSignum: {signum_version()}\n\n"
    body += _("Fehlerbeschreibung:") + "\n\n" + _("Erwartetes Ergebnis:") + "\n\n" + _("Tatsächliches Ergebnis:") + "\n\n"
    body += _("Bei Erkennungsfehlern bitte TB2-/TBL- und LST-Datei manuell anhängen.")
    return "mailto:" + SUPPORT_EMAIL + "?" + urlencode({"subject": subject, "body": body}, quote_via=quote)


def show_error_report(parent, app_title):
    dialog = tk.Toplevel(parent)
    dialog.title(_("Fehler melden …"))
    dialog.transient(parent)
    center_window(dialog, 600, 220, parent=parent)
    dialog.minsize(480, 220)
    body = ttk.Frame(dialog, padding=18)
    body.pack(fill="both", expand=True)
    for index, message in enumerate((
        _("Beschreibe den Fehler und das erwartete Ergebnis."),
        _("Bei Erkennungsfehlern: TB2-/TBL-Datei und aus Signum exportierte LST-Datei privat per E-Mail senden."),
        _("Keine vertraulichen Dateien öffentlich anhängen."),
    )):
        ttk.Label(body, text=message, wraplength=530, foreground="#b45309" if index == 2 else "").pack(anchor="w", pady=(0, 10))
    ttk.Label(body, text=SUPPORT_EMAIL).pack(anchor="w")
    buttons = ttk.Frame(body)
    buttons.pack(side="bottom", fill="x")
    ttk.Button(buttons, text=_("GitHub-Issue öffnen"),
               command=lambda: webbrowser.open(ISSUE_URL)).pack(side="left")
    ttk.Button(buttons, text=_("E-Mail schreiben"),
               command=lambda: webbrowser.open(email_url(app_title))).pack(side="left", padx=8)
    ttk.Button(buttons, text=_("Schließen"), command=dialog.destroy).pack(side="right")
