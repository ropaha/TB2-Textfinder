"""Shared modal settings dialog for all Signum Textfinder applications."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from tb2.i18n import _, available_languages
from tb2.settings import dialog_settings, save_options, settings_path
from tb2.window_position import center_window
from tb2.app_identity import apply_window_icon

LANGUAGE_NAMES = {
    "de": "Deutsch", "en": "English", "da": "Dansk",
    "fr": "Français", "it": "Italiano", "nl": "Nederlands", "pl": "Polski",
}


def language_choices(current, available):
    """Keep the saved language selectable even if its catalog is missing."""
    codes = {code.replace("_", "-") for code in available}
    codes.add(current.replace("_", "-"))
    return {
        f"{LANGUAGE_NAMES.get(code.split('-')[0], code)} ({code})": code
        for code in sorted(codes)
    }


def changed_options(original, values):
    """Only save edited fields, preserving concurrent unrelated changes."""
    return {key: value for key, value in values.items()
            if key in original and original[key] != value}


def show_settings(parent):
    """Return saved changes, or None when cancelled. Language applies on restart."""
    original = dialog_settings()
    dialog = tk.Toplevel(parent)
    dialog.title(_("Einstellungen"))
    dialog.transient(parent)
    apply_window_icon(dialog)
    center_window(dialog, 760, 420, parent=parent)
    dialog.minsize(620, 360)
    body = ttk.Frame(dialog, padding=14)
    body.pack(fill="both", expand=True)
    tabs = ttk.Notebook(body)
    tabs.pack(fill="both", expand=True)
    variables = {}
    result = None

    def tab(title):
        frame = ttk.Frame(tabs, padding=14)
        tabs.add(frame, text=title)
        frame.columnconfigure(1, weight=1)
        return frame

    def directory(frame, row, key, label):
        var = tk.StringVar(dialog, value=original[key])
        variables[key] = var
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=6)
        ttk.Entry(frame, textvariable=var).grid(row=row, column=1, sticky="ew", padx=8)

        def browse():
            current = var.get()
            selected = filedialog.askdirectory(parent=dialog,
                initialdir=current if Path(current).is_dir() and current else None)
            if selected:
                var.set(selected)

        ttk.Button(frame, text=_("Ordner wählen …"), command=browse).grid(row=row, column=2)

    def check(frame, row, key, label):
        var = tk.BooleanVar(dialog, value=original[key])
        variables[key] = var
        ttk.Checkbutton(frame, text=label, variable=var).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=6)

    general = tab(_("Allgemein"))
    ttk.Label(general, text=_("Sprache")).grid(row=0, column=0, sticky="w")
    choices = language_choices(original["language"], available_languages())
    selected = next(label for label, code in choices.items()
                    if code == original["language"].replace("_", "-"))
    language = tk.StringVar(dialog, value=selected)
    ttk.Combobox(general, textvariable=language, values=list(choices),
                 state="readonly").grid(row=0, column=1, sticky="ew", padx=8)
    ttk.Label(general, text=_("Die Sprachänderung wird nach einem Neustart wirksam."),
              wraplength=540).grid(row=1, column=0, columnspan=2, sticky="w", pady=12)

    folders = tab(_("Verzeichnisse"))
    directory(folders, 0, "folder", _("Suchordner"))
    directory(folders, 1, "export_folder", _("Exportordner"))
    directory(folders, 2, "regression_json_folder", _("JSON-Ordner"))
    directory(folders, 3, "resource_folder", _("Ressourcenordner"))

    search = tab(_("Suche und Verarbeitung"))
    check(search, 0, "recursive", _("Unterordner einbeziehen"))
    check(search, 1, "whole_word", _("Nur ganze Wörter"))
    check(search, 2, "case_sensitive", _("Groß-/Kleinschreibung beachten"))

    analyzer = tab(_("Analyzer"))
    check(analyzer, 0, "analyzer_include_ignored", _("Ignorierte Prüffälle berücksichtigen"))
    check(analyzer, 1, "analyzer_resource_enabled", _("Ressourcen überprüfen"))
    directory(analyzer, 2, "analyzer_resource_root", _("Signum-Stammordner"))

    def save():
        nonlocal result
        values = {key: var.get() for key, var in variables.items()}
        values["language"] = (original["language"] if language.get() == selected
                              else choices[language.get()])
        changes = changed_options(original, values)
        for key in ("folder", "export_folder", "regression_json_folder",
                    "resource_folder", "analyzer_resource_root"):
            if key not in changes or not changes[key]:
                continue
            try:
                path = Path(changes[key]).resolve()
                valid = path.is_dir() and not (
                    key == "folder" and path in settings_path().resolve().parents)
            except (OSError, ValueError):
                valid = False
            if not valid:
                messagebox.showerror(_("Einstellungen"),
                                     _("Bitte einen gültigen Ordner auswählen."),
                                     parent=dialog)
                return
            changes[key] = str(path)
        if changes and not save_options(changes):
            messagebox.showerror(_("Einstellungen"), _("Speichern fehlgeschlagen"),
                                 parent=dialog)
            return
        result = changes
        dialog.destroy()

    buttons = ttk.Frame(body)
    buttons.pack(fill="x", pady=(12, 0))
    ttk.Button(buttons, text=_("Abbrechen"), command=dialog.destroy).pack(side="right")
    ttk.Button(buttons, text=_("Speichern"), command=save).pack(side="right", padx=8)
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.bind("<Escape>", lambda event: dialog.destroy())
    dialog.wait_visibility()
    dialog.grab_set()
    dialog.wait_window()
    return result
